"""All tests are offline. No API key, provider account or paid calls required."""
import json
import unittest
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from app.audit import analyze, AuditError, URL, LIMIT, SCHEMAS
from app.main import app
from app.cases import CASES, check
from app.corpus import pack, rank, SOURCES, verify, CACHE, lines

ITEMS = pack("compact")
HIT = {"anchor": "pf:5717", "quote": "a value of True indicates that the element *should* take part in attention."}
REPORT = {"findings": [{"verdict": "changed", "trigger": "A", "impact": "B", "recommendation": "C",
                        "evidence": [HIT]}]}


def response(value, status="completed", usage=True):
    data = {"status":status,"output":[{"type":"reasoning"},
                {"type":"message","content":[{"type":"output_text","text":json.dumps(value)}]}]}
    if usage:
        data["usage"] = {"input_tokens":123,"output_tokens":12,"output_tokens_details":{"reasoning_tokens":7},"input_tokens_details":{"cached_tokens":11}}
    return httpx.Response(200, json=data)


class Cases(unittest.TestCase):
    def test_simulation(self):
        for cid in CASES:
            c = check(cid)
            if cid == "M04":
                self.assertLess(c["delta"], c["tolerance"])
                self.assertIsNone(c["repaired"])
            else:
                self.assertGreater(c["delta"], .1)
                self.assertLess(c["residual"], c["tolerance"])
        self.assertAlmostEqual(check("M01")["source"][-1],5.189703492710268)
        self.assertEqual(check("M01")["target"][-1],-2.)
        self.assertAlmostEqual(check("M02")["source"][-1],.24131129665715703)
        self.assertAlmostEqual(check("M03")["source"][-1]/2,check("M03")["target"][-1])

    def test_combination_controls(self):
        a = check("M06")
        self.assertAlmostEqual(a["source"][2], a["target"][2])
        for i in (0, 1, 3):
            self.assertNotAlmostEqual(a["source"][i], a["target"][i])
        b = check("M07")
        self.assertAlmostEqual(b["source"][-1], 2.36475593556)
        self.assertAlmostEqual(b["target"][-1], 2.62652337504)
        self.assertAlmostEqual(sum(b["source"][:2])/2, 2*b["source"][-1])

    def test_rank(self):
        self.assertTrue(rank(ITEMS,"unnormalized logits")[0].startswith("pl:"))
        self.assertRaises(ValueError, verify, SOURCES[0], b"wrong")

    @unittest.skipUnless(all((CACHE/s["source_id"]).is_file() for s in SOURCES), "No optional corpus")
    def test_all_lines(self):
        items = pack("expanded")
        for s in SOURCES:
            sid=s["source_id"]
            full = "\n".join(p["text"] for p in items.values() if p["source_id"]==sid)
            self.assertEqual(full.split("\n"), (CACHE/sid).read_text(encoding="utf8").splitlines())
        self.assertGreater(len(lines(items)),400_000)

    def test_examples(self):
        with TestClient(app) as client:
            self.assertEqual(client.get("/").status_code,200)
            self.assertEqual(len(client.get("/api/catalog").json()["cases"]),11)
            for cid in CASES:
                self.assertEqual(client.get("/api/check/"+cid).status_code,200)
                data=client.post("/api/audit",json={"case_id":cid,"mode":"sample"}).json()
                self.assertIsNone(data["model"])
                self.assertIsNone(data["metrics"]["input"])
                self.assertTrue(all(e["verified"] for f in data["findings"] for e in f["evidence"]))
                self.assertEqual(len(data["findings"]), {"M05":3,"M06":2,"M07":2,"M08":2,"M09":2,"M10":2,"M11":2}.get(cid,1))

    def test_controls(self):
        with patch.dict("os.environ",{"SUBQ_API_KEY":""}), TestClient(app) as c:
            body={"case_id":"M01","mode":"full"}
            self.assertEqual(c.post("/api/audit",json=body).status_code,409)
            self.assertEqual(c.post("/api/audit",json={**body,"prompt":"other"}).status_code,422)
            self.assertEqual(c.post("/api/audit",json=body,headers={"Origin":"https://wrong.example"}).status_code,403)
            self.assertEqual(c.post("/api/audit",json={"k":"x"*3000}).status_code,413)
            self.assertEqual(c.get("/api/check/not-a-check").status_code,404)


class Provider(unittest.IsolatedAsyncioTestCase):
    async def call(self, mode, callback):
        async with httpx.AsyncClient(transport=httpx.MockTransport(callback),trust_env=False) as client:
            return await analyze("M01",mode,ITEMS,client,"fake")

    async def test_full(self):
        calls=[]
        def handler(request):
            self.assertEqual(str(request.url),URL)
            body=json.loads(request.content)
            expected = 600 if body["text"]["format"]["name"] == "audit" else 120
            self.assertEqual(request.extensions["timeout"]["read"], expected)
            self.assertNotIn("max_output_tokens",body)
            self.assertEqual(body["text"]["format"]["schema"],SCHEMAS["audit"])
            self.assertNotIn("previous_response_id",body)
            self.assertTrue(all(f"[{key}]" in body["input"] for key in ITEMS))
            self.assertNotIn("仅对布尔掩码",body["input"])
            calls.append(body)
            return response(REPORT)
        report=await self.call("full",handler)
        self.assertEqual(len(calls),1)
        self.assertTrue(report["findings"][0]["evidence"][0]["verified"])
        self.assertEqual(report["findings"][0]["evidence"][0]["first"],5719)
        self.assertEqual(report["metrics"]["input"],123)

    async def test_search(self):
        calls=[]
        def handler(request):
            body=json.loads(request.content)
            self.assertLessEqual(len(body["input"].encode()),LIMIT)
            calls.append(body["text"]["format"]["name"])
            expected = 600 if body["text"]["format"]["name"] == "audit" else 120
            self.assertEqual(request.extensions["timeout"]["read"], expected)
            self.assertNotIn("max_output_tokens",body)
            if len(calls)<3:
                return response({"queries":["bool value should participate","memory_mask"]})
            return response(REPORT)
        report=await self.call("retrieval",handler)
        self.assertEqual(calls,["lookup","lookup","audit"])
        self.assertEqual(report["metrics"]["cached"],33)
        self.assertEqual(report["metrics"]["input"],369)
        self.assertEqual(report["metrics"]["answer"],15)
        self.assertEqual(report["metrics"]["reasoning"],21)
        self.assertEqual(report["metrics"]["output"],36)
        self.assertTrue(report["metrics"]["window_ok"])

    async def test_unsupported_claim(self):
        data={"findings":[{**REPORT["findings"][0],"evidence":[{**HIT,"anchor":"invented"},
                                                               {**HIT,"quote":"a fake sentence."}]}]}
        r=await self.call("full",lambda req:response(data,usage=False))
        self.assertEqual(r["findings"][0]["verdict"], "insufficient")
        self.assertEqual(r["metrics"]["evidence"],0)
        self.assertIsNone(r["metrics"]["input"])

    async def test_unknown_reasoning(self):
        for details in ({}, {"reasoning_tokens":13}):
            data = response(REPORT).json()
            data["usage"]["output_tokens_details"] = details
            report = await self.call("full", lambda req: httpx.Response(200,json=data))
            self.assertIsNone(report["metrics"]["answer"])
            self.assertEqual(report["metrics"]["output"],12)

    async def test_isolated_findings(self):
        good = REPORT["findings"][0]
        missing = {k:v for k,v in good.items() if k != "trigger"}
        for bad in (missing, {**good,"trigger":"  "}, {**good,"trigger":""},
                    {**good,"private-name":"private-value"}, None):
            data = {"findings":[bad,good]}
            result = await self.call("full",lambda req: response(data))
            rejected, valid = result["findings"]
            self.assertEqual(rejected["verdict"],"insufficient")
            self.assertIsNone(rejected["trigger"])
            self.assertFalse(rejected["evidence"])
            self.assertNotIn("private",json.dumps(rejected))
            self.assertEqual(valid["verdict"],"changed")
            self.assertEqual(result["metrics"]["evidence"],1)

    async def test_redacted_validation(self):
        bad = {**REPORT["findings"][0], "verdict":"private-value", "private-key":"hidden"}
        with self.assertRaises(AuditError) as ctx:
            await self.call("full", lambda req: response({"findings":[bad]}))
        detail = str(ctx.exception)
        self.assertIn("findings.0.verdict (literal_error)", detail)
        self.assertIn("findings.0.* (extra_forbidden)", detail)
        self.assertNotIn("private", detail)
        self.assertNotIn("hidden", detail)

    async def test_incomplete_reason(self):
        def handler(request):
            return httpx.Response(200,json={"status":"incomplete",
                "incomplete_details":{"reason":"max_output_tokens"}})
        with self.assertRaisesRegex(AuditError,"max_output_tokens"):
            await self.call("retrieval",handler)

    async def test_upstream_failures(self):
        for value in [response({"findings":[]}),response(REPORT,status="incomplete"),
                      httpx.Response(200,content=b"not-json"), httpx.Response(429,text="secret body")]:
            with self.assertRaises(AuditError) as ctx:
                await self.call("full",lambda req:value)
            self.assertNotIn("secret body",str(ctx.exception))
        def timeout(request):
            raise httpx.ReadTimeout("timeout")
        with self.assertRaises(AuditError) as ctx:
            await self.call("full",timeout)
        self.assertEqual(ctx.exception.status,504)

if __name__ == "__main__":
    unittest.main()
