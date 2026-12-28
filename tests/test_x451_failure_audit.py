import unittest
from tools.audit_x451_failures import diagnose
from tools.x450_confirmed_intent import digest

class FailureAuditTest(unittest.TestCase):
    def test_first_broken_contract_not_lexical_miss(self):
        old = dict(id="case",table="table",gold_column=0,gold_value=digest("green"),
                   target=1,supported=False,projection_missing=True)
        record = {"sql":[["",x] for x in "select count ( * ) from w where c1 = 'green'".split()],
                  "nl":["how","many","green","items"]}
        out = diagnose(old, record, ["color"], [["Red"],["Green"],["Blue"]])
        self.assertEqual(out["cause"],"gold_column_not_binary")
        self.assertTrue(out["generic_representable"])
        self.assertTrue(out["mention"])
        self.assertEqual(out["lexical_strictly_better"],0)
        self.assertEqual(out["lexical_tied"],1)
        with self.assertRaises(AssertionError):
            diagnose(dict(old,target=2),record,["color"],[["Red"],["Green"],["Blue"]])

if __name__=="__main__":
    unittest.main()
