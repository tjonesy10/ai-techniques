import copy,json,unittest
from pathlib import Path
from tools.x606_compare import compare,verify,audit
ROOT=Path(__file__).resolve().parents[1]/'runs/X606-dev-001'
class TestFrozenComparison(unittest.TestCase):
    def setUp(self):
        self.refs=json.loads((ROOT/'references.json').read_text())
    def test_record(self):
        out=audit(self.refs)
        self.assertEqual(out,json.loads((ROOT/'comparison.json').read_text()))
        self.assertTrue(verify(self.refs,compare(self.refs)))
        self.assertEqual(out['mutations_rejected'],15)
    def test_no_retroactive_answer(self):
        claim=compare(self.refs)
        self.assertEqual([r['answer_status'] for r in claim['rows']],['correct','hold','correct','correct'])
        claim['rows'][1]['answer_status']='correct'
        self.assertFalse(verify(self.refs,claim))
    def test_proxy_scope_and_reference_mutation(self):
        claim=compare(self.refs)
        refs=copy.deepcopy(self.refs)
        refs['references'][2]['variant']='clean'
        self.assertFalse(verify(refs,claim))
        refs=copy.deepcopy(self.refs)
        refs['references'][0]['valid_sets']=[]
        self.assertFalse(verify(refs,claim))
