import unittest
from tools.x510_dynamic_dependencies import execute, history, read_stamp
from tools.x510_verify import oracle

class DependencyTests(unittest.TestCase):
    def test_contract(self):
        row={'selector':(1,1,True),'export_quantity':(2,1,True),'export_price':(10,1,True),'export_deduction':(3,1,True)}
        result=execute(row,0)
        self.assertEqual(result['value'],17)
        self.assertEqual(set(result['deps']),set(row))
        self.assertEqual(oracle(row,0)['value'],17)
    def test_guard_missing(self):
        self.assertIsNone(execute({},0)['value'])
        self.assertEqual(execute({},0)['deps'],{'selector':None})
    def test_revision(self):
        row={'selector':(1,1,True)}
        changed={'selector':(1,2,True)}
        self.assertNotEqual(read_stamp(row,('selector',)),read_stamp(changed,('selector',)))
        self.assertEqual(read_stamp(row,('selector',),True),read_stamp(changed,('selector',),True))
