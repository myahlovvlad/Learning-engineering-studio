import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from les_runtime import Runtime,menu

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"test.sqlite"
        self.r=Runtime(self.path)
        self.r.init("s")
    def tearDown(self):
        self.r.close()
        self.tmp.cleanup()
    def change(self,op,**kw):
        return self.r.mutate("s",self.r.show("s")["revision"],op,**kw)
    def test_persistence(self):
        self.change("advance",stage="ALIGN")
        other=Runtime(self.path)
        try:
            self.assertEqual(other.show("s")["stage"],"ALIGN")
        finally:
            other.close()
    def test_invalid_transition(self):
        with self.assertRaises(ValueError):
            self.change("advance",stage="RELEASE")
        self.assertEqual(self.r.show("s")["revision"],0)
    def test_stale(self):
        self.change("advance",stage="ALIGN")
        with self.assertRaises(ValueError):
            self.r.mutate("s",0,"advance",stage="PROTOTYPE")
    def test_questions(self):
        for i in range(5): self.change("question",text=str(i))
        with self.assertRaises(ValueError): self.change("question",text="six")
        with self.assertRaises(ValueError): self.change("advance",stage="ALIGN")
        self.change("resolve")
        self.change("advance",stage="ALIGN")
    def test_dependencies(self):
        self.change("block",id="B1",text="one")
        self.change("block",id="B2",text="two",depends=["B1"])
        self.change("block",id="B3",text="three",depends=["B2"])
        self.change("lock",id="B3")
        s=self.change("edit",id="B1",text="new",semantic=True)
        self.assertTrue(s["blocks"]["B3"]["review_required"])
        self.assertEqual(s["blocks"]["B3"]["text"],"three")
        self.assertEqual(self.r.impact(s["blocks"],"B1"),["B2","B3"])
    def test_lock(self):
        self.change("block",id="B1",text="one")
        self.change("lock",id="B1")
        with self.assertRaises(ValueError): self.change("edit",id="B1",text="new")
        self.assertEqual(self.r.show("s")["blocks"]["B1"]["text"],"one")
    def test_history(self):
        self.change("block",id="B1",text="one")
        self.change("edit",id="B1",text="new")
        h=self.r.history("s")
        self.assertEqual(h[1]["before"]["blocks"]["B1"]["text"],"one")
        self.assertEqual(h[1]["after"]["blocks"]["B1"]["text"],"new")
    def test_menu(self):
        for stage in ("DISCOVER","REVIEW","RELEASE"):
            m=menu(stage)
            self.assertTrue(2<=len(m)<=5)
            self.assertTrue(all({"command","purpose","when","expected_result","recommendation"}<=x.keys() for x in m))
    def test_approval(self):
        self.change("decision",id="D1",text="problem-first")
        self.change("block",id="B1",text="one")
        self.change("approve",id="B1")
        self.assertEqual(self.r.show("s")["blocks"]["B1"]["approval"],"accepted")
        self.change("edit",id="B1",text="new")
        self.assertEqual(self.r.show("s")["blocks"]["B1"]["approval"],"draft")
    def test_render(self):
        self.change("block",id="B1",text="one")
        self.change("block",id="B2",text="two")
        self.assertEqual(self.r.render("s"),"one\n\ntwo")
if __name__=="__main__":
    unittest.main()
