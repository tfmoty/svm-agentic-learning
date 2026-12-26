import tempfile
import unittest
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
class PracticeTests(unittest.TestCase):
    def test_eight_cells_and_restart_dependency_recovery(self):
        self.assertTrue((ROOT/'svm_lab/practice.py').exists(), 'real execution module required')
        from svm_lab.practice import run_cell
        with tempfile.TemporaryDirectory() as d:
            events=[]
            ns=None
            for n in range(1,9):
                result, ns=run_cell(n, ns, Path(d), lambda k,p: events.append((k,p)))
                self.assertTrue(result['stdout'])
                self.assertEqual(result['cell'],n)
            self.assertEqual(len(ns['rows']),14)
            self.assertTrue(0 <= ns['test_result']['balanced_accuracy'] <= 1)
            self.assertTrue(set(ns['dev_idx']).isdisjoint(ns['test_idx']))
            self.assertEqual(len(ns['dev_idx'])+len(ns['test_idx']),569)
            np.testing.assert_allclose(ns['final_model'].named_steps['scale'].mean_, ns['X_dev'].mean(axis=0))
            self.assertTrue((Path(d)/'boundary.png').exists())
            self.assertTrue((Path(d)/'comparison.png').exists())
            recovered,_=run_cell(5,None,Path(d),lambda k,p: events.append((k,p)))
            self.assertTrue(recovered['stdout'])
            self.assertEqual([p['cell'] for k,p in events if k=='dependency_replayed'],[1,2,3,4])
    def test_mini_requires_explicit_parameters(self):
        self.assertTrue((ROOT/'svm_lab/practice.py').exists())
        from svm_lab.practice import mini_attempt,mini_final
        for invalid in ({},{'kernel':'linear','C':1,'gamma':'scale','reason':'x'}, {'kernel':'rbf','C':float('nan'),'gamma':'scale','reason':'x'}):
            with self.assertRaises(ValueError): mini_attempt(invalid)
        a=mini_attempt(dict(kernel='rbf',C=1,gamma='scale',reason='TEST ONLY'))
        self.assertNotIn('test',a)
        self.assertIn('cv_mean',a)
        self.assertIn('balanced_accuracy', mini_final(a))

if __name__=='__main__':unittest.main()
