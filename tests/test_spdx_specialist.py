import tempfile
import unittest
from pathlib import Path
from runtime import spdx_specialist as rt

class SourceAdmittedTrie(unittest.TestCase):
    def setUp(self):
        self.rows={'AB':['first',False],'ABC':['second',True],'Ab':['third',False]}
        self.bank=rt.compile_bank('1','a'*64,self.rows)
    def test_exact_state(self):
        for q in ('AB','ABC','Ab','A','AB!','ab','','AC','☃'):
            self.assertEqual(self.bank.lookup(q),self.rows.get(q))
    def test_revision_binding_and_replay(self):
        new=rt.compile_bank('2','b'*64,self.rows)
        with tempfile.TemporaryDirectory() as d:
            db=rt.connect(Path(d)/'db');rt.setup(db)
            self.assertTrue(rt.advance(db,None,rt.binding(self.bank)))
            def checked(bank,q):
                return rt.check(rt.proposal(bank,'r',q,self.rows.get(q)),bank,self.rows,'r',q)
            old=checked(self.bank,'AB')
            s,receipt=rt.publish(db,old)
            self.assertEqual(s,'first')
            self.assertEqual(rt.publish(db,old),('replay',receipt))
            self.assertEqual(rt.publish(db,checked(self.bank,'Ab')),('conflict',None))
            self.assertTrue(rt.advance(db,rt.binding(self.bank),rt.binding(new)))
            self.assertEqual(rt.publish(db,old),('stale',None))
            self.assertEqual(db.execute("SELECT body FROM receipts WHERE v='1'").fetchone(),(receipt,))
            self.assertEqual(rt.publish(db,checked(new,'AB'))[0],'first')
            db.close()
    def test_wrong_data(self):
        with self.assertRaises(ValueError):
            rt.acquire('3.27.0',b'{}',rt.sha(b'{}'))
        p=rt.proposal(self.bank,'r','AB',self.rows['Ab'])
        self.assertIsNone(rt.check(p,self.bank,self.rows,'r','AB'))
