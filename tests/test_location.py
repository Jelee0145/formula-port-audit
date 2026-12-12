import unittest
from app.audit import Evidence, grounded
from app.corpus import pack, CACHE, SOURCES
from app.probes import experiments


class Location(unittest.TestCase):
    quote = "The attention masking has the form of the upper left causal bias"

    def locate(self, text, seen, anchor="pa:5722"):
        return grounded(Evidence(anchor=anchor,quote=text),seen)

    @unittest.skipUnless(all((CACHE/s["source_id"]).is_file() for s in SOURCES), "No optional corpus")
    def test_previous_wrong_module(self):
        seen = pack("expanded")
        result = self.locate(self.quote, seen)
        self.assertFalse(result["verified"])
        self.assertEqual(result["anchor"],"pa:5722")
        self.assertEqual(result["relocated"]["anchor"],"pf:5722")
        self.assertEqual(result["relocated"]["first"],5723)
        self.assertTrue(self.locate(self.quote,seen,"pf:5722")["verified"])
        del seen["pf:5722"]
        self.assertNotIn("relocated",self.locate(self.quote,seen))

    def test_no_guessing(self):
        entry = pack("compact")["pf:5722"]
        seen = {"pf:5722":entry}
        for text in ("upper left causal bias",self.quote.upper(),self.quote+"!"):
            self.assertNotIn("relocated",self.locate(text,seen))
        seen["copy"] = dict(entry,anchor="copy")
        self.assertNotIn("relocated",self.locate(self.quote,seen))
        seen = {"pf:5722":dict(entry,text=self.quote+" "+self.quote)}
        self.assertNotIn("relocated",self.locate(self.quote,seen))

    def test_multiline_whitespace(self):
        hit = self.locate("alignment  (see :class:`torch.nn.attention.bias.CausalBias`)",pack("compact"))
        self.assertEqual((hit["relocated"]["first"],hit["relocated"]["last"]),(5723,5724))


class Overrides(unittest.TestCase):
    def test_wave(self):
        trials=experiments("M10")["trials"]
        for trial in trials.values():
            self.assertEqual([r["label"] for r in trial["rows"]],
                             [r["label"] for r in trials["000"]["rows"]])
        self.assertIsNone(trials["000"]["rows"][3]["candidate"])
        self.assertEqual(trials["101"]["rows"][3]["candidate"],4)
        self.assertEqual(trials["110"]["rows"][4]["candidate"],3)
        corrected=trials["111"]["rows"]
        self.assertEqual([r["candidate"] for r in corrected[:7]], [3,1,4,8,2,1,4])
        self.assertEqual(corrected[7]["candidate"],2)

    def test_gauge(self):
        trials=experiments("M11")["trials"]
        for code in ("000","001","101","011","111"):
            trial = trials[code]
            self.assertEqual([r["candidate"] for r in trial["rows"][-2:]],[.125,2.5])
        self.assertEqual([r["candidate"] for r in trials["111"]["rows"][:4]],[.125,1.125,2,4])
        self.assertEqual(trials["110"]["rows"][-1]["candidate"],4)
        self.assertEqual(trials["101"]["rows"][3]["candidate"],2)
        self.assertEqual(trials["011"]["rows"][3]["candidate"],5)
