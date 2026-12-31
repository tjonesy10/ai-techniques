import unittest
from tools.x574_inventory import contains, tokens, line_at, word_key
from tools.audit_x574 import verify

class TestInventory(unittest.TestCase):
    def test_token_boundaries(self):
        self.assertFalse(contains(tokens('springboard'),tokens('spring')))
        self.assertTrue(contains(tokens('A spring, then rain.'),tokens('spring then')))
        self.assertEqual(word_key('Ice Cream'),'ice_cream')
    def test_identity(self):
        data=b'00000000 00 n 01 bank 0 000 | institution; "bank example"\n'
        self.assertEqual(line_at(data,0,'bank','n'),'institution; "bank example"')
        for offset,lemma,pos in ((1,'bank','n'),(0,'wrong','n'),(0,'bank','v')):
            with self.assertRaises(ValueError):line_at(data,offset,lemma,pos)
    def test_audit_guard(self):
        r={'source':'a','candidate':[1,2]}
        verify(r,r.copy())
        with self.assertRaises(ValueError):verify({'source':'b','candidate':[1,2]},r)
        with self.assertRaises(ValueError):verify({'source':'a','candidate':[1]},r)
