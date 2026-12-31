import unittest
from tools.x596_dory_proposals import parse
from tools.audit_x596 import valid_json
class StrictParse(unittest.TestCase):
    def test_admissible(self):
        for f in (parse,valid_json):
            self.assertEqual(f(b'{"n":1}'.hex(),'brace'),{'n':1})
    def test_invalid(self):
        for f in (parse,valid_json):
            for s in (b'{}',b'[]',b'{"n":1,"n":2}',b'{"n":NaN}',b'{"n":1e999}',b'prefix {"n":2}',b'{"n":',b'{"n":1} tail',b'\xff'):
                self.assertIsNone(f(s.hex(),'brace'),s)
            self.assertIsNone(f(b'{"n":1}'.hex(),'cap'))
