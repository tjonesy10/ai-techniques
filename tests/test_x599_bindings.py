import copy,json,unittest
from pathlib import Path
from tools.x599_inputs import IDS,PRIOR_IDS,MANIFEST,encode,sha
from tools.x599_bindings import bind,proposal
ROOT=Path(__file__).resolve().parents[1]

class Cohort(unittest.TestCase):
    def test_split(self):
        m=json.loads(MANIFEST.read_bytes())
        ids=[g['ids'][0] for g in m['groups'] if g['cohort']=='unassigned' and len(g['ids'])==1]
        self.assertEqual(tuple(sorted(set(ids)-set(PRIOR_IDS),key=lambda s:sha(('X599-fresh-bindings:'+s).encode()))[:8]),IDS)
        self.assertFalse(set(IDS)&set(PRIOR_IDS))

    def test_recorded_scope(self):
        m=json.loads((ROOT/'runs/X599-dev-001/manifest.json').read_bytes())
        b=json.loads((ROOT/'runs/X599-dev-001/bindings.json').read_bytes())
        self.assertEqual(tuple(x['scene_id'] for x in m['items']),IDS)
        self.assertEqual(len(m['receipts']),25)
        self.assertEqual({x['scene_id'] for x in b['results']},{x['scene_id'] for x in m['items'] if x['admitted']})
        self.assertFalse(b['reference_access'])
        self.assertTrue(all(r['operational']=='HOLD' for r in b['results']))
        self.assertEqual(sum(r['graph_receipt'] is not None for r in b['results']),2)

    def test_proxy_and_query_authority(self):
        source={'story':'A causes B. B is a concept.','schema':{'datasets':{'data.parquet':{'columns':{'A':{},'B1':{}}}}},
                'prompt':'effect of **A** on **B**','inputs':{'observed_vars':['A','B']},'response_schema':{}}
        row=dict(admitted=True,input_sha256=sha(encode(source)),task_type='identification',scene_id='test',contract_sha256='a'*64)
        p=proposal(['A','B'],[('observed',1),('conceptual_only',1)],[(0,1,1)],'method',(0,1))
        result=bind(row,source,p)
        self.assertEqual(result['operational'],'HOLD')
        self.assertEqual(result['graph_receipt']['all_sets'],[[]])
        self.assertEqual(result['extra_columns'],['B1'])
        for mutate in (lambda p:p['nodes'][1].update(status='observed'),lambda p:p['query'].reverse(),lambda p:p.update(operational='RELEASE')):
            bad=copy.deepcopy(p);mutate(bad)
            with self.assertRaises(ValueError):bind(row,source,bad)
