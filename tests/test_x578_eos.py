import copy
import unittest

from tools.audit_x578 import audit
from tools.x578_eos import cohort, lexical


class EosQualificationTests(unittest.TestCase):
    def setUp(self):
        self.rows = cohort()
        self.receipts = []
        for row in self.rows:
            order = [x[0] for x in row["options"]]
            winner = ("left", "right", "hold", "hold")[row["case"]]
            self.receipts.append({"id": row["id"], "options": order, "tokens": 10,
                                  "p": [1.0 if c == winner else 0.0 for c in order]})

    def test_exact_gold_and_holds(self):
        stats = audit(self.rows, self.receipts)
        self.assertEqual(stats["both_correct"], 16)
        self.assertEqual(stats["false_actions"], 0)
        self.assertEqual(stats["unstable"], 0)
        self.assertEqual(sum(row["case"] >= 2 for row in self.rows), 16)
        self.assertTrue(all(lexical(r) in ("left", "right", "hold") for r in self.rows))

    def test_corrupt_receipts(self):
        for mutation in ("drop", "duplicate", "nan", "order", "sum", "tokens"):
            with self.subTest(mutation=mutation):
                x = copy.deepcopy(self.receipts)
                if mutation == "drop": x.pop()
                if mutation == "duplicate": x[-1] = x[0]
                if mutation == "nan": x[0]["p"][0] = float("nan")
                if mutation == "order": x[0]["options"].reverse()
                if mutation == "sum": x[0]["p"] = [0.1,0.1,0.1]
                if mutation == "tokens": x[0]["tokens"] = 0
                with self.assertRaises(ValueError):
                    audit(self.rows, x)

    def test_false_action_count(self):
        x = copy.deepcopy(self.receipts)
        r = next(r for r in x if r["id"] == "report-2-0")
        r["p"] = [0.8,0.1,0.1]
        stats = audit(self.rows, x)
        self.assertEqual(stats["false_actions"], 1)
        self.assertEqual(stats["unstable"], 1)
        self.assertEqual(stats["both_correct"], 15)
