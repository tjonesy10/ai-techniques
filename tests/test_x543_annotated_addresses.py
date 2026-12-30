import unittest
from fractions import Fraction
from tools import x543_annotated_addresses as x

class AnnotatedAddressesTest(unittest.TestCase):
    def test_same_value_different_coordinates(self):
        doc={"table":[["","2023","2024"],["Revenue","8","8"],["Cost","8","5"]],
             "pre_text":["Revenue was 8."],"post_text":[]}
        bank=x.candidates(doc)
        gold=x.mapped({"mappings":[{"table":[1,2]}]},doc,{})
        self.assertEqual(gold,{("table",1,2,0)})
        self.assertEqual(bank[("table",1,1,0)][0],Fraction(8))
        self.assertEqual(bank[("table",1,2,0)][0],Fraction(8))
        self.assertEqual(x.ranks("Revenue 2024",bank)["local"][0],("table",1,2,0))
        self.assertEqual({a:v[0] for a,v in bank.items()},x.independent(doc))

    def test_invalid_mapping(self):
        doc={"table":[[""]],"pre_text":["Value 5."],"post_text":[]}
        for m in [{"table":[1,0]},{"paragraph_1":[0,99]},{"paragraph_2":[0,1]}]:
            with self.subTest(m=m),self.assertRaises(ValueError):
                x.mapped({"mappings":[m]},doc,{1:0})

    def test_parenthesized_reference_scan_disagreement(self):
        # Preserve the discovered discrepancy pending a new adjudicated protocol.
        doc={"table":[],"pre_text":["Article 50(2) of a treaty."],"post_text":[]}
        self.assertNotEqual(set(x.candidates(doc)),set(x.independent(doc)))
