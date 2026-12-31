"""Post-run behavioral regression checks for the frozen evaluator."""
import copy,json,unittest
from pathlib import Path
from tools.x602_compare import compare,verify,audit
ROOT=Path(__file__).resolve().parents[1]/'runs/X602-dev-001'
class Comparison(unittest.TestCase):
    def setUp(self):
        self.refs=json.loads((ROOT/'references.json').read_bytes())
        self.result=compare(self.refs)
    def test_replay(self):
        self.assertEqual(audit(self.refs),json.loads((ROOT/'comparison.json').read_bytes()))
        self.assertTrue(verify(self.refs,self.result))
    def test_reference_changes(self):
        for change in (lambda r:r['references'][0]['edges'][0].reverse(),
                       lambda r:r['references'][0]['observed'].pop(),
                       lambda r:r['references'][0]['source'].update(path='stale/path')):
            ref=copy.deepcopy(self.refs);change(ref)
            self.assertFalse(verify(ref,self.result))
    def test_two_axes_and_holds(self):
        rows=self.result['rows']
        self.assertEqual(sum(r['observed_exact'] is True for r in rows),3)
        self.assertEqual(sum(r['measured_calibration_only'] for r in rows),6)
        self.assertTrue(all(not r['measured_reference_available'] for r in rows))
        self.assertEqual([r['answer_status'] for r in rows],['hold','hold','correct'])
        self.assertTrue(all(r['operational']=='HOLD' for r in rows))
