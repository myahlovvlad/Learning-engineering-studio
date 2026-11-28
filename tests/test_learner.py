import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from learner_state import LearnerStore, recommendation
class LearnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'state.sqlite';self.store=LearnerStore(self.path)
    def tearDown(self):
        self.store.close();self.tmp.cleanup()
    def test_matched_scale(self):
        self.store.record('L1','T1',40,prediction=80)
        self.assertEqual(self.store.summary('L1')['mean_signed_error_pp'],40)
    def test_assisted_excluded(self):
        self.store.record('L1','T1',40,prediction=80,assistance='hint')
        self.assertEqual(self.store.summary('L1')['calibration_n'],0)
    def test_missing_optional(self):
        self.store.record('L1','T1',70)
        self.assertEqual(self.store.summary('L1')['calibration_n'],0)
    def test_invalid(self):
        with self.assertRaises(ValueError): self.store.record('L1','T1',101)
    def test_reflection_persists(self):
        self.store.record('L1','T1',70,reflection='Проверить предпосылки')
        other=LearnerStore(self.path)
        try: self.assertEqual(other.summary('L1')['attempts'][0]['reflection'],'Проверить предпосылки')
        finally: other.close()
    def test_assessment_restriction(self):
        self.assertEqual(recommendation(40,80,'independent',True)['action'],'record_only')
    def test_isolation(self):
        self.store.record('L1','T1',70)
        self.assertEqual(self.store.summary('L2')['attempts'],[])
