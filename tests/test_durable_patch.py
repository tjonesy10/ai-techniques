import tempfile,unittest
from pathlib import Path
from runtime import durable_patch as rt,recurrent_pointer as rp

class Batch(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=rt.connect(Path(self.tmp.name)/'db');rt.setup(self.db)
        self.doc={'x':1,'other':1};self.scope='report';self.src='source'
        rt.initialize(self.db,self.scope,self.src,self.doc)
    def tearDown(self):self.db.close();self.tmp.cleanup()
    def start(self,patch):
        b=rt.binding(self.scope,self.src,0,self.doc,patch,'job')
        self.assertEqual(rt.start(self.db,b,self.doc,patch),'first')
        return b
    def claim(self):return rt.claim(rt.get_job(self.db,self.scope,'job'))
    def step(self):return rt.stage(self.db,self.scope,'job',self.claim(),rp.decode_direct)
    def current(self):return rt.current(self.db,self.scope)
    def test_failure_not_published(self):
        self.start([{'op':'replace','path':'/x','value':2},{'op':'test','path':'/other','value':False}])
        self.assertEqual(self.step(),'working');self.assertEqual(self.current()['doc'],self.doc)
        self.assertEqual(self.step(),'failed')
        self.assertEqual(rt.settle(self.db,self.scope,'job',self.claim()),('hold',None))
        self.assertEqual(self.current()['doc'],self.doc)
        self.assertIsNone(rt.get_receipt(self.db,self.scope,'job'))
    def test_stale_working_and_same_value(self):
        self.start([{'op':'test','path':'/x','value':1}])
        before=self.claim()
        rt.advance_same(self.db,self.scope,'new')
        self.assertEqual(rt.stage(self.db,self.scope,'job',before,rp.decode_direct),'hold')
        self.assertEqual(self.current()['doc'],self.doc)
    def test_same_value_success_historical(self):
        self.start([{'op':'test','path':'/x','value':1}]);self.assertEqual(self.step(),'ready')
        s,r=rt.settle(self.db,self.scope,'job',self.claim());self.assertEqual(s,'first')
        self.assertEqual(self.current()['epoch'],1)
        rt.advance_same(self.db,self.scope,'new')
        self.assertEqual(rt.settle(self.db,self.scope,'job',self.claim()),('historical',r))
        self.assertEqual(self.current()['epoch'],2)
    def test_unsupported_plan(self):
        for p in ([],[{'op':'add','path':'/new','value':1}],[{'op':'remove','path':''}],[{'op':'test','path':'/x'}],[{'op':'replace','path':None,'value':1}]):
            b=rt.binding(self.scope,self.src,0,self.doc,p,'job')
            self.assertEqual(rt.start(self.db,b,self.doc,p),'hold')
        self.assertIsNone(rt.get_job(self.db,self.scope,'job'))
