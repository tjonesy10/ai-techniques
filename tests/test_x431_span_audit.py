import unittest,json
from tools.x431_span_probe import candidates,FIELDS,grammar
from tools.x431_span_audit import strict,decode,baseline,safe_agreement,exact

class SpanAudit(unittest.TestCase):
    def setUp(self):
        self.text="REGION: US\nSubtotal: $17.00\nTotal: $23.00\nEmail: person@example.org\nInvoice ID: XX-1234"
        _,self.c=candidates(self.text)
    def test_spans_and_order(self):
        self.assertEqual([x["value"] for x in self.c["amount"]],["$23.00","$17.00"])
        for xs in self.c.values():
            for x in xs:self.assertEqual(self.text[x["start"]:x["end"]],x["value"])
    def test_bad_indices_and_duplicate(self):
        obj=dict.fromkeys(FIELDS,0);obj["amount"]=3
        self.assertIsNone(strict(json.dumps(obj),"index",self.c))
        obj["amount"]=True
        self.assertIsNone(strict(json.dumps(obj),"index",self.c))
        self.assertIsNone(strict('{"email":0,'+json.dumps(dict.fromkeys(FIELDS,0))[1:],"index",self.c))
    def test_decoding_and_wrong_source(self):
        obj=dict.fromkeys(FIELDS,0);obj["amount"]=2
        val=decode(strict(json.dumps(obj),"index",self.c),self.c)
        self.assertEqual(val["amount"],"$17.00")
        self.assertFalse(safe_agreement(val,self.c))
        self.assertFalse(exact(val,baseline(self.c)))
    def test_grammar_range(self):
        self.assertIn('amount ::= "0" | "1" | "2"',grammar(self.c,"index"))
        self.assertIn('amount ::= string | "null"',grammar(self.c,"raw"))
if __name__=="__main__":unittest.main()
