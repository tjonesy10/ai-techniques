import unittest
from tools.x215_run import Case
from tools.x216_run import pack,unpack,sha
class SnapshotTest(unittest.TestCase):
    def test_order_persistence(self):
        c=Case('payment_cleanup',1,1);c.evidence['bank_check'].invalidated.add(1);c.files.add('foo');c.closed=True
        b=pack({'OBL-A':c},1,2,'abcd');r=unpack(b,sha(b),1,2,'abcd')
        self.assertEqual(list(r['OBL-A'].evidence),['legal_entity_profile','bank_check','tax_check'])
        self.assertTrue(r['OBL-A'].closed);self.assertEqual(b,pack(r,1,2,'abcd'))
        with self.assertRaises(ValueError):unpack(b,sha(b),1,3,'abcd')
