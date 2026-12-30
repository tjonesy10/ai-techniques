import tempfile,unittest
from pathlib import Path
from runtime import schema_advisory_worker as w, cross_service_dependency as dep
from runtime.persistent_worker import hash_of
class SchemaWorkerTest(unittest.TestCase):
    def test_type_and_bounds(self):
        self.assertTrue(w.limited_valid({'maximum':0},True))
        self.assertFalse(w.limited_valid({'maximum':0},1))
        self.assertTrue(w.limited_valid({'minLength':2},'😀a'))
        self.assertFalse(w.limited_valid({'minItems':2},[1]))
        with self.assertRaises(ValueError):w.limited_valid({'minItems':True},[])
    def test_no_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'db'
            self.assertEqual(w.publish(p,'x',1,'s',{'minimum':0},1,b'key'),('held',None))
    def test_bound_permission(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'db';key=b'fixture';s={'minLength':2};d='ok'
            v=hash_of(s);dep.install(p,'s',1,v)
            target='schema-report:'+hash_of(d)
            offer=dep.offer(p,'x',1,target,'refresh',[['s',1,v]])
            body=dict(task='x',rev=1,mode='refresh',source='s',source_rev=1,value=v,source_epoch=1,target_epoch=1,offer=offer,target=target)
            self.assertEqual(dep.approve(p,body,dep.sign(body,key),key),'accepted')
            self.assertEqual(w.publish(p,'x',1,'s',s,'not ok',key),('held',None))
            status,receipt=w.publish(p,'x',1,'s',s,d,key)
            self.assertEqual(status,'publish')
            self.assertEqual(w.publish(p,'x',1,'s',s,d,key),('reuse',receipt))
            dep.install(p,'s',2,v)
            self.assertEqual(w.publish(p,'x',1,'s',s,d,key),('held',None))
