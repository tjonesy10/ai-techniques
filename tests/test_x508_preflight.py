import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from x508_preflight import development, inventory, template


class MathQAPreflightTests(unittest.TestCase):
    def test_number_masked_group(self):
        self.assertEqual(template("There are 12 boxes, 2 red and 5 blue."),
                         template("There are 8 boxes, 1 red and 3 blue."))
        self.assertNotEqual(template("12 red boxes"), template("12 blue boxes"))

    def test_inventory_rejects_fraction_decimal_signed_and_large(self):
        self.assertEqual(inventory("There are 2 items, 3 groups and 4 items."), [2, 3, 4])
        for p in ("2.5 and 3 and 4", "2/3 and 4 and 5", "-2 and 3 and 4",
                  "1000000 and 2 and 3", "2 and 2 and 3"):
            self.assertIsNone(inventory(p))

    def test_explicit_evidence_does_not_ignore_conflict(self):
        row = {"annotated_formula": "subtract(9, 2)", "Rationale": "9 - 2 = 7"}
        self.assertEqual(development(row, [9, 2, 4]), "unique_agrees")
        row["Rationale"] += "; 9 - 4 = 5"
        self.assertEqual(development(row, [9, 2, 4]), "multiple_explicit_equations")
        row["Rationale"] = "9 - 4 = 5"
        self.assertEqual(development(row, [9, 2, 4]), "unique_disagrees")
        row["Rationale"] = "The difference is seven."
        self.assertEqual(development(row, [9, 2, 4]), "no_explicit_source_equation")
