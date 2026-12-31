"""Scope selection regressions; no network or model files."""
import copy,json,unittest
from tools.x595_fresh_symbolic import IDS,MANIFEST,MANIFEST_SHA,sha
from tools.audit_x595 import FIELDS,canonical
class FreshCohortTests(unittest.TestCase):
    def test_frozen_ids(self):
        data=MANIFEST.read_bytes()
        self.assertEqual(sha(data),MANIFEST_SHA)
        groups=json.loads(data)['groups']
        unassigned=[g['ids'][0] for g in groups if g['cohort']=='unassigned' and len(g['ids'])==1]
        self.assertEqual(tuple(sorted(unassigned,key=lambda s:sha(('X595-fresh-symbolic:'+s).encode()))[:12]),IDS)
        other={i for g in groups if g['cohort']!='unassigned' for i in g['ids']}
        self.assertFalse(set(IDS)&other)
    def test_projection_schema_excludes_metadata(self):
        self.assertEqual(FIELDS,{'story','schema','prompt','response_schema','inputs'})
        self.assertNotIn('scoring_key',FIELDS)
        a={'schema':{},'story':'α','prompt':'?', 'response_schema':{},'inputs':{}}
        b=dict(reversed(list(a.items())))
        self.assertEqual(canonical(a),canonical(b))
if __name__=='__main__':unittest.main()
