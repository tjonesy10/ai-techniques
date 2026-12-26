import tempfile,pathlib,unittest
from tools.x215_run import Case
from tools.x217_run import initialize,save,restore,root
class DeltaTest(unittest.TestCase):
    def test_dirty_and_tombstone(self):
        with tempfile.TemporaryDirectory() as p:
            db=initialize(pathlib.Path(p)/'state.sqlite')
            c=Case('payment_cleanup',1,1);cases={'OBL-1':c};idx={}
            _,dig,n,_=save(db,cases,{'OBL-1'},idx,1,1,'prefix1',True)
            self.assertEqual(n,1);rest,r,t,f=restore(db,1,1,'prefix1',root(idx),dig);self.assertEqual((t,f),(0,1))
            c.closed=True;_,dig,n,_=save(db,cases,{'OBL-1'},idx,1,2,'prefix2',True)
            rest,r,t,f=restore(db,1,2,'prefix2',root(idx),dig);self.assertEqual((t,f),(1,0));self.assertTrue(rest['OBL-1'].closed)
            _,dig,n,_=save(db,rest,set(),idx,1,3,'prefix3',True)
            self.assertEqual(n,0)
            with self.assertRaises(ValueError):restore(db,1,3,'wrong',root(idx),dig)
            db.close()
