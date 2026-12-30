import tempfile
import unittest
from pathlib import Path
from runtime.clarification_ledger import Ledger,sign
from tools.x534_regex_durable_clarification import expand
from tools.x530_regex_clarification import prepare

class ClarificationLedgerTest(unittest.TestCase):
    def test_revision_and_conflicts(self):
        key=b'test'
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'db'
            l=Ledger(path,key)
            self.assertTrue(l.advance('x',0,1))
            mac=sign(key,'x',1,'a',True)
            self.assertEqual(l.record('x',1,'a',True,mac),'stored')
            self.assertEqual(l.record('x',1,'a',True,mac),'replay')
            self.assertEqual(l.record('x',1,'a',False,mac),'held')
            self.assertEqual(l.record('x',1,'a',False,sign(key,'x',1,'a',False)),'held')
            l.close()
            l=Ledger(path,key)
            self.assertEqual(l.current('x',1),[('a',True)])
            self.assertTrue(l.advance('x',1,2))
            self.assertIsNone(l.current('x',1))
            self.assertEqual(l.current('x',2),[])
            self.assertEqual(l.record('x',1,'a',True,mac),'held')
            self.assertEqual(l.history('x',1),[('a',True)])
            self.assertFalse(l.advance('x',1,2))
            l.close()
    def test_retain_labels_and_hold_empty(self):
        f,p,*_=prepare([(0,0,'a'),(1,0,'b')])
        ids,h=expand(f,p,[('a',True)],lambda w:w=='a')
        self.assertEqual(ids,(0,))
        self.assertNotIn('a',[w for w,_ in h])
        self.assertEqual(expand(f,p,[('a',False),('b',False)],lambda w:True),((),[]))
