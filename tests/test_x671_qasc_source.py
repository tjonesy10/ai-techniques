import unittest
from tools.x671_qasc_source import extract, norm, partition

def row(i,q="q",f1="fact one",f2="fact two"):
    return dict(id=i,question=q,fact1=f1,fact2=f2,choices={"label":list("ABCDEFGH"),"text":list("abcdefgh")})

class TestAdmission(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(norm("Ｆoo—BAR!"),"foo bar")
    def test_swapped_facts(self):
        p=partition([extract(row("a"))],[extract(row("b","other","fact two","fact one"))],set())
        self.assertEqual(p["train"]["eligible"],0)
        self.assertEqual(p["validation"]["eligible"],0)
    def test_duplicate_and_prior(self):
        p=partition([extract(row("a")),extract(row("b","q","different","extra"))],
                    [extract(row("c","new","blocked","unique"))],{"blocked"})
        self.assertEqual(p["train"]["quarantined"],2)
        self.assertEqual(p["validation"]["quarantined"],1)
    def test_unique_choices(self):
        r=row("a");r["choices"]["text"][0]="B"
        self.assertIsNone(extract(r))
    def test_valid(self):
        p=partition([extract(row("a"))],[extract(row("b","other","x","y"))],set())
        self.assertEqual([p[x]["eligible"] for x in p],[1,1])
