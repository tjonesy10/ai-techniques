from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from copy import deepcopy
import json
from tools.x583_dory_causal import prepare
from tools.audit_x583 import cohort_check


class DoryCausalTest(TestCase):
    def test_frozen_cohort_and_audit(self):
        with TemporaryDirectory() as t:
            path=Path(t)
            prepare(path); data=json.loads((path/"cohort.json").read_text())
            gold=cohort_check(data,path)
            self.assertEqual(len(gold),16)
            self.assertEqual(list(gold.values()).count("HOLD"),4)
            bad=deepcopy(data);bad["rows"][0]["q"]="3/8"
            with self.assertRaises(AssertionError):cohort_check(bad,path)
            bad=deepcopy(data);bad["rows"][3]["label"]="DECREASE"
            with self.assertRaises(AssertionError):cohort_check(bad,path)
            (path/"input-0.tsv").write_text("wrong")
            with self.assertRaises(AssertionError):cohort_check(data,path)
