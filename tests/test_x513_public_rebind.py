import unittest
from tools.x513_public_rebind import QUERIES, key, oracle, OLD, NEW, audit

class RebindTest(unittest.TestCase):
    def test_case_count(self):
        self.assertEqual(len(QUERIES),156)
        self.assertEqual(len(set(QUERIES)),156)
    def test_key_preserves_index_base_but_not_percentage_metadata(self):
        for unit in ('index','mom_percent'):
            q=('final',unit,6,1,'sum')
            a=[{'value':10,'base':2017,'release':OLD}]
            b=[{'value':10,'base':2022,'release':NEW}]
            self.assertEqual(key(q,a)==key(q,b),unit=='mom_percent')
            self.assertNotEqual(key(q,a),key(q,[{'value':11,'base':2017}]))
    def test_gap_and_ambiguity(self):
        q=QUERIES[0]
        self.assertEqual(oracle({},1,q,'current')['status'],'wait')
        self.assertEqual(oracle({},1,q,'historical_new')['status'],'wait')
        self.assertEqual(oracle({},2,q,'unspecified')['status'],'ask')
    def test_audit_rejects_actual_wrong_receipt(self):
        refs={}
        for d,base in ((OLD,2017),(NEW,2022)):
            refs[d]={(s,u,m):dict(value=1,base=base,release=d,sha256='example',status='r',row=s,column=m,month=m,unit=u) for s,u,_,_,_ in QUERIES for m in range(6,11)}
        from tools.x513_public_rebind import MODES
        out=[[oracle(refs,stage,q,mode) for q in QUERIES for mode in MODES] for stage in range(3)]
        self.assertEqual(audit(refs,out)['exact'],1872)
        out[2][0]['result']=999
        self.assertEqual(audit(refs,out)['exact'],1871)
