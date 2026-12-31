import json
import unittest
from pathlib import Path
from tools.x579_tokenizer import parts, inputs
from tools.audit_x579 import audit, controls

ROOT=Path(__file__).resolve().parents[1]

class TokenizerParity(unittest.TestCase):
    def test_frozen_receipt_and_controls(self):
        receipt=json.loads((ROOT/"runs/X579-dev-001/results.json").read_text())
        rows=receipt["records"]
        prior={r["id"]:r["tokens"] for r in json.loads((ROOT/"runs/X578-dev-001/results.json").read_text())["records"]}
        prompts={r["id"]:parts(r) for r in inputs(ROOT)}
        expected={r["id"]:{"parts":prompts[r["id"]],"ids":[n for s in r["segments"] for n in s["default"]],
           "positions":r["default_endpoints"],"query":r["default_query"],"vocab":300000} for r in rows}
        diff=audit(rows,prior,expected)
        self.assertEqual(len(rows),44)
        self.assertEqual(diff["default"],[])
        self.assertEqual(diff["prior"],[])
        self.assertEqual(diff["special"],[])
        self.assertEqual(diff["fixed"],[["edge-arabic",0],["edge-arabic",1]])
        self.assertEqual(controls(rows,prior,expected),5)
