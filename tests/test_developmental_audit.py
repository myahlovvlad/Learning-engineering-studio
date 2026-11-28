import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from les_runtime import Runtime
from developmental_audit import AuditStore, WEIGHTS, score

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.runtime=Runtime(Path(self.tmp.name)/"db.sqlite")
        self.a=AuditStore(self.runtime)
        self.s=self.a.create("audit","lesson","same scope","Old example. Another fragment.")
    def tearDown(self):
        self.runtime.close()
        self.tmp.cleanup()
    def evidence(self,phase="before",level="partial"):
        for i in WEIGHTS:
            self.s=self.a.evidence("audit",self.s["revision"],phase,i,level,"lesson:1","observed","reason")
    def proposal(self,id="P1",old="Old example.",new="New example.",depends=None):
        self.s=self.a.propose("audit",self.s["revision"],id,["B1.2"],old,new,"reason",depends or [])
    def approval(self,id="P1",decision="accepted"):
        self.s=self.a.approve("audit",self.s["revision"],id,decision,"Author explicitly chose "+id)
    def apply(self,ids=("P1",),commit=True):
        return self.a.validate("audit",self.s["revision"],list(ids),self.s["source_sha256"],commit)
    def test_weights_and_unknown(self):
        self.assertEqual(len(WEIGHTS),19)
        self.assertEqual(sum(WEIGHTS.values()),100)
        self.assertEqual(score({})["range"],[0,100])
        self.assertIsNone(score({})["normalized_assessed"])
    def test_half_and_na(self):
        self.assertEqual(score({i:{"level":"partial"} for i in WEIGHTS})["earned"],50)
        self.assertEqual(score({"B1.1":{"level":"na"}})["na"],7)
    def test_full_workflow(self):
        self.evidence()
        self.proposal()
        self.approval()
        preview=self.apply(commit=False)
        self.assertEqual(preview["revised"],"New example. Another fragment.")
        self.assertEqual(self.a.get("audit")["revision"],self.s["revision"])
        self.s=self.apply()
        self.evidence("after","full")
        self.assertEqual(self.a.compare("audit")["delta"],50)
        report=self.a.export("audit")
        self.assertEqual(len(report["history"]),41)
        self.assertEqual(report["state"]["revised_sha256"],preview["revised_sha256"])
    def test_unapproved_and_stale(self):
        self.evidence()
        self.proposal()
        with self.assertRaises(ValueError):self.apply()
        self.approval()
        with self.assertRaises(ValueError):self.a.validate("audit",self.s["revision"]-1,["P1"],self.s["source_sha256"],True)
        with self.assertRaises(ValueError):self.a.validate("audit",self.s["revision"],["P1"],"bad",True)
        self.assertEqual(self.a.get("audit")["revision"],self.s["revision"])
    def test_dependencies_and_rejected(self):
        self.evidence()
        self.proposal()
        self.proposal("P2","Another fragment.","Other.",["P1"])
        self.approval("P2")
        with self.assertRaises(ValueError):self.apply(("P2",))
        self.approval("P1","rejected")
        with self.assertRaises(ValueError):self.apply(("P1","P2"))
    def test_overlap_and_immutable(self):
        self.evidence()
        self.proposal()
        with self.assertRaises(ValueError):self.proposal()
        self.proposal("P2","example.","replacement.")
        self.approval()
        self.approval("P2")
        with self.assertRaises(ValueError):self.apply(("P1","P2"))
    def test_incomplete_and_locked(self):
        with self.assertRaises(ValueError):self.proposal()
        self.evidence()
        self.proposal()
        with self.assertRaises(ValueError):self.a.evidence("audit",self.s["revision"],"before","A1.1","full","a","b","c")
        self.approval()
        self.s=self.apply()
        self.assertIsNone(self.a.compare("audit")["delta"])
        with self.assertRaises(ValueError):self.a.evidence("audit",self.s["revision"],"after","A1.1","na","a","b","c")
    def test_persistence(self):
        self.evidence()
        self.runtime.close()
        self.runtime=Runtime(Path(self.tmp.name)/"db.sqlite")
        self.a=AuditStore(self.runtime)
        self.assertEqual(self.a.scores("audit")["before"]["earned"],50)

if __name__=="__main__":unittest.main()
