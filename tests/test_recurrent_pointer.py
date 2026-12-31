import json,unittest
import numpy as np
from runtime import recurrent_pointer as rt
from tools.x570_pointer_patch import ObjectPairs,reconstruct,eligibility

class Pointer(unittest.TestCase):
    def test_escapes_and_boundary(self):
        valid={'':[],'/':[''],'//':['',''],'/a~1b/~01':['a/b','~1'],'/~0':['~'],'/café/~1':['café','/'],'/0':['0']}
        for dtype in (np.float32,np.float64):
            bank=rt.compile_bank(dtype)
            for path,answer in valid.items():
                self.assertEqual(rt.decode_recurrent(path,bank),answer)
                self.assertEqual(rt.decode_direct(path),answer)
            for path in ('missing','/a~','/a~2','/~/', '~0','/~１'):
                with self.assertRaises(rt.Bad):rt.decode_recurrent(path,bank)
                with self.assertRaises(rt.Bad):rt.decode_direct(path)
    def test_nested_json_and_revision(self):
        doc={'a/b':[True,'target'],'~1':'same'}
        patch=[{'op':'replace','path':'/a~1b/1','value':'new'},{'op':'test','path':'/a~1b/1','value':'new'}]
        r=rt.run(doc,patch,rt.decode_direct,True)
        self.assertTrue(r['ok']);self.assertEqual(r['result'],rt.digest({'a/b':[True,'new'],'~1':'same'}))
        self.assertTrue(all(x[2] for x in r['controls']))
        self.assertIn([0,'stale',True],r['controls']);self.assertEqual(doc['a/b'][1],'target')
        self.assertFalse(rt.run(doc,[{'op':'test','path':'/a~1b/0','value':1}],rt.decode_direct)['ok'])
        self.assertFalse(rt.run(doc,[{'op':'test','path':'/a~1b/01','value':'target'}],rt.decode_direct)['ok'])
    def test_duplicate_quarantine(self):
        with self.assertRaises(ValueError):
            reconstruct(json.loads('{"doc":[{"k":1,"k":2}]}',object_pairs_hook=ObjectPairs))
        self.assertEqual(eligibility({'doc':{},'patch':[{'op':'remove','path':''}],'error':'x'}),'root-remove')
