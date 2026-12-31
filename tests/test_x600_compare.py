"""Post-measurement regression assertions; no changes to frozen evaluator."""
import copy,json,unittest
from pathlib import Path
from tools.x600_compare import compare,verify,audit
ROOT=Path(__file__).resolve().parents[1]/'runs/X600-dev-001'
class Comparison(unittest.TestCase):
    def setUp(self):
        self.refs=json.loads((ROOT/'references.json').read_bytes())
        self.result=compare(self.refs)
    def test_replay(self):
        self.assertEqual(audit(self.refs),json.loads((ROOT/'comparison.json').read_bytes()))
        self.assertTrue(verify(self.refs,self.result))
    def test_reverse_edge_and_mask_and_family(self):
        for change in (lambda r:r['references'][0]['edges'][0].reverse(),
                       lambda r:r['references'][0]['observed'].pop(),
                       lambda r:r['references'][0]['valid_sets'].append([])):
            ref=copy.deepcopy(self.refs);change(ref)
            self.assertFalse(verify(ref,self.result))
    def test_answer_and_operational_boundary(self):
        self.assertEqual(sum(r['answer_status']=='correct' for r in self.result['rows']),1)
        self.assertTrue(all(r['operational']=='HOLD' for r in self.result['rows']))
        self.assertEqual(sum(r['observed_exact'] is True for r in self.result['rows']),3)
