import copy,json,unittest
from pathlib import Path
from tools.x601_dispatch import bind,proposal,sha,encode
from tools.x601_inputs import IDS,PRIOR_IDS,IDS599
ROOT=Path(__file__).resolve().parents[1]
def fixture(edges,kind,statuses=('observed','observed','observed'),observed=('X','Y','Z')):
    keys={'method_label':'method','n_valid_adjustment_sets':'n','all_minimal_adjustment_sets':'adjustment_sets','identifiable_boolean':'identifiable'}
    source={'story':'X Y Z','schema':{'datasets':{'data.parquet':{'columns':{'X1':{},'Y':{},'Z':{}}},'calibration.parquet':{'columns':{'X':{},'Y':{},'Z':{}}}}},
            'prompt':'effect of **X** on **Y**','inputs':{'observed_vars':list(observed)},'response_schema':{'properties':{keys[kind]:{}}}}
    task='counterfactual_identification' if kind=='identifiable_boolean' else 'identification'
    row=dict(admitted=True,input_sha256=sha(encode(source)),task_type=task,task_id=task+'__'+kind,scene_id='fixture',contract_sha256='a'*64)
    return row,source,proposal(['X','Y','Z'],[(s,1) for s in statuses],[(a,b,1) for a,b in edges],(0,1))
class Dispatcher(unittest.TestCase):
    def test_trivial_zero_priority(self):
        out=bind(*fixture([(2,0),(2,1)],'method_label'))
        self.assertEqual(out['answer'],{'method':'trivial_zero'})
        self.assertEqual(out['axes'][0]['measured'],'calibration_only')
        self.assertEqual(out['axes'][0]['conceptual'],'observed')
        self.assertEqual(out['extra_main'],['X1'])
    def test_count_and_minimal(self):
        for k,w in [('method_label',{'method':'backdoor'}),('n_valid_adjustment_sets',{'n':1}),('all_minimal_adjustment_sets',{'adjustment_sets':[['Z']]})]:
            self.assertEqual(bind(*fixture([(2,0),(2,1),(0,1)],k))['answer'],w)
    def test_hidden_and_unsupported(self):
        o=bind(*fixture([(2,0),(2,1),(0,1)],'method_label',('observed','observed','latent'),('X','Y')))
        self.assertIsNone(o['answer']);self.assertEqual(o['reason'],'NO_BACKDOOR_NOT_NON_ID')
        o=bind(*fixture([(0,1)],'identifiable_boolean'))
        self.assertIsNone(o['answer']);self.assertEqual(o['operational'],'HOLD')
    def test_mask_conflict(self):
        row,s,p=fixture([(0,1)],'method_label')
        p['nodes'][0]['conceptual']='latent'
        with self.assertRaises(ValueError):bind(row,s,p)
    def test_source_cohort(self):
        m=json.loads((ROOT/'runs/X601-dev-001/manifest.json').read_bytes());b=json.loads((ROOT/'runs/X601-dev-001/bindings.json').read_bytes())
        self.assertFalse(set(IDS)&(set(PRIOR_IDS)|set(IDS599)))
        self.assertEqual(len(m['receipts']),25)
        self.assertEqual({r['scene_id'] for r in b['rows']},{r['scene_id'] for r in m['items'] if r['admitted']})
        self.assertTrue(all(r['operational']=='HOLD' for r in b['rows']))
