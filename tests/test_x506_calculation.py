import unittest
from tools.x506_calculation import execute
class CalculationTest(unittest.TestCase):
    def setUp(self):
        self.v=dict(inv={'A':8,'B':2,'C':0},order='forward',r=dict(op='div',a=8,b=2,y=4))
    def test_reference_and_wrong_execution(self):
        self.assertEqual(execute(self.v,'div A B'),(4,True))
        self.assertEqual(execute(self.v,'sub A B'),(6,False))
    def test_reject(self):
        for p in ('div A C','div B A','add A A','mul A Z','add A B extra','hold',None):
            self.assertEqual(execute(self.v,p),(None,False))
    def test_missing(self):
        v=self.v|{'order':'missing'}
        self.assertEqual(execute(v,'div A B'),(4,False))
    def test_runner_rejects_alias_without_truncation(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from tools.x506_run_models import run
        with TemporaryDirectory() as d:
            p=Path(d);f=p/'direct.tsv';f.write_text('frozen')
            with self.assertRaises(ValueError):
                run(p,p/'probe',p/'weight','direct',1,'direct.tsv')
            self.assertEqual(f.read_text(),'frozen')
