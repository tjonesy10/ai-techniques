"""Selection regression tests after frozen metadata-only run."""
import json,unittest
from pathlib import Path
from tools.x603_select import KINDS,select,prior
ROOT=Path(__file__).resolve().parents[1]
class Selection(unittest.TestCase):
    def setUp(self):
        self.r=json.loads((ROOT/'runs/X603-dev-001/selection.json').read_bytes())
    def test_selection_replay(self):
        self.assertEqual(select(self.r['candidates']),self.r['selected'])
        self.assertEqual(select(list(reversed(self.r['candidates']))),self.r['selected'])
    def test_no_overlap(self):
        p=prior();s={x['scene_id'] for x in self.r['selected']}
        self.assertEqual(len(s),4)
        self.assertTrue(s<={g['ids'][0] for g in p[591]['groups'] if g['cohort']=='unassigned' and len(g['ids'])==1})
        self.assertTrue(s.isdisjoint({x['scene_id'] for k in (595,599,601) for x in p[k]['items']}))
    def test_duplicate_and_balanced(self):
        rows=[{'scene_id':f'scene_{i:06}','output_variant':k} for i,k in enumerate(KINDS*4)]
        self.assertEqual([x['output_variant'] for x in select(rows)],sum(([k]*2 for k in KINDS),[]))
        with self.assertRaises(ValueError):select(rows+rows[:1])
