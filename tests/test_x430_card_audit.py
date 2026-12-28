import unittest
from decimal import Decimal
from tools.x430_card_audit import parse,valid,grounded,labeled,exact,mutation

class FieldCardTests(unittest.TestCase):
    def test_json_type_and_duplicates(self):
        fields={"quantity":"number","confirmed":"boolean"}
        self.assertTrue(valid(parse('{"quantity":1,"confirmed":false}'),fields))
        for bad in ('{"quantity":true,"confirmed":false}','{"quantity":1,"quantity":2,"confirmed":false}','{"quantity":NaN,"confirmed":false}','{"quantity":1,"confirmed":false,"extra":0}'):
            self.assertFalse(valid(parse(bad),fields))
    def test_grounding_does_not_establish_field(self):
        fields={"quantity":"number","total":"number"}
        text="Quantity: 12\nTotal: $420\nUnit price: $35"
        right={"quantity":Decimal(12),"total":Decimal(420)}
        wrong={"quantity":Decimal(35),"total":Decimal(420)}
        self.assertTrue(grounded(wrong,fields,text))
        self.assertFalse(exact(wrong,right))
        self.assertTrue(exact(labeled(fields,text),right))
    def test_ambiguous_label_held(self):
        self.assertEqual(labeled({"total":"number"},"Total: 123\nTotal: 456"),{})
    def test_mutation_wrong_reference(self):
        fields={"total":"number"}
        ref={"total":Decimal(12)}
        self.assertFalse(exact(mutation(ref,fields,"Subtotal: 5\nTotal: 12"),ref))
