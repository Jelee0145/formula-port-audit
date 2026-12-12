"""Cross-document tasks and closed numerical candidates, entirely offline."""
import json
import unittest
import httpx
from fastapi.testclient import TestClient
from app.audit import analyze, LIMIT
from app.cases import GUIDE
from app.corpus import case_pack, pack, CACHE, SOURCES
from app.main import app
from app.probes import experiments


class ProbeTests(unittest.TestCase):
    def test_registered_trials(self):
        with TestClient(app) as c:
            for cid in ("M07", "M08", "M09", "M10", "M11"):
                data = c.get("/api/check/"+cid).raise_for_status().json()
                trials = data["experiments"]["trials"]
                width=3 if cid in ("M10","M11") else 2
                self.assertEqual(len(trials), 2**width)
                for code, trial in trials.items():
                    self.assertEqual(trial["passed"], code == "1"*width)
                    self.assertEqual(trial["passed"], all(
                        r["candidate"] is not None and abs(r["candidate"]-r["source"]) <= 1e-10 for r in trial["rows"]))

    def test_old_m07_advice(self):
        trials = experiments("M07")["trials"]
        denominator = trials["01"]["rows"][0]
        self.assertAlmostEqual(denominator["candidate"], 1.3132616875)
        self.assertGreater(denominator["error"], trials["00"]["rows"][0]["error"])

    def test_decode_controls(self):
        trials = experiments("M08")["trials"]
        self.assertAlmostEqual(trials["00"]["rows"][2]["source"], 2.46367, places=5)
        self.assertAlmostEqual(trials["00"]["rows"][2]["candidate"], 2)
        self.assertAlmostEqual(trials["10"]["rows"][2]["error"], 0)
        self.assertGreater(trials["10"]["rows"][7]["error"], .2)
        self.assertAlmostEqual(trials["01"]["rows"][7]["error"], 0)

    def test_distill_controls(self):
        rows = experiments("M09")["trials"]["10"]["rows"]
        self.assertAlmostEqual(rows[0]["error"], 0)
        self.assertAlmostEqual(rows[1]["source"], .42165, places=5)
        self.assertAlmostEqual(rows[1]["candidate"], .21659, places=5)
        self.assertAlmostEqual(rows[2]["error"], 0)

    def test_contract_anchors(self):
        with TestClient(app) as c:
            for cid, keys in [("M08",("offset","window")), ("M09",("codec","macro"))]:
                d=c.post("/api/audit",json={"case_id":cid,"mode":"sample"}).raise_for_status().json()
                for f,key in zip(d["findings"],keys,strict=True):
                    self.assertEqual([e["anchor"] for e in f["evidence"]], GUIDE[key][-1])
                    for e in f["evidence"]:
                        self.assertTrue(e["verified"])
                        if e["source_id"] in ("layout","release","policy"):
                            self.assertEqual(e["url"],f"#{e['source_id']}-L{e['first']}")

    @unittest.skipUnless(all((CACHE/s["source_id"]).is_file() for s in SOURCES), "No optional corpus")
    def test_expanded_boundaries(self):
        base = pack("expanded")
        self.assertEqual(len(case_pack("M07",base)),577)
        for cid in ("M08","M09","M10","M11"):
            self.assertEqual(len(case_pack(cid,base)),589 if cid in ("M08","M09") else 594)
        self.assertEqual(len(base),577)


class PromptTests(unittest.IsolatedAsyncioTestCase):
    async def test_same_inputs_no_answers(self):
        base = pack("compact")
        self.assertEqual(len(base),22)
        for cid in ("M08","M09","M10","M11"):
            hashes = set()
            for mode in ("full","retrieval"):
                calls = []
                def handle(request):
                    payload=json.loads(request.content)
                    body=payload["input"]
                    purpose=payload["text"]["format"]["name"]
                    calls.append(purpose)
                    if mode=="full":
                        for sid in (("release","layout","policy") if cid in ("M08","M09") else ("build","profiles","patches","units")):
                            for n in range(2,6):
                                self.assertIn(f"[{sid}:{n}]",body)
                    else:
                        self.assertLessEqual(len(body.encode()), LIMIT)
                    for key in ("offset","window","codec","macro","tail","edge","knee","gain"):
                        self.assertNotIn(GUIDE[key][3],body)
                    self.assertNotIn("只隔离窗口",body)
                    obj = {"queries":["Cedar-R2 RING-B","Iris-4 AMBER"]} if purpose=="lookup" else {
                        "findings":[dict(verdict="insufficient",trigger="test",impact="test",
                                         recommendation="test",evidence=[])]}
                    return httpx.Response(200,json={"status":"completed","output":[{"type":"message",
                        "content":[{"type":"output_text","text":json.dumps(obj)}]}]})
                async with httpx.AsyncClient(transport=httpx.MockTransport(handle),trust_env=False) as client:
                    d=await analyze(cid,mode,base,client,"fake")
                self.assertEqual(calls, ["audit"] if mode=="full" else ["lookup","lookup","audit"])
                hashes.add(d["corpus_hash"])
            self.assertEqual(len(hashes),1)
