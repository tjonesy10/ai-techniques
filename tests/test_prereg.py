"""Preregistration validator catches post-hoc and backdated records."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tools.validate_prereg import payload_hash, validate

ROOT = Path(__file__).resolve().parents[1]


class PreregTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        shutil.copytree(ROOT / "data", self.root / "data")
        shutil.copytree(ROOT / "docs", self.root / "docs")

    def test_published_preregistrations_validate(self):
        self.assertEqual(validate(self.root), [])

    def test_hash_mismatch(self):
        path = self.root / "data" / "preregistrations.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        rows[0]["frozen_hash"] = "0" * 64
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        errors = validate(self.root)
        self.assertTrue(any("frozen_hash mismatch" in error for error in errors), errors)

    def test_transition_freeze_is_narrow_and_tamper_evident(self):
        path = self.root / "data" / "preregistrations.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        x88 = next(row for row in rows if row["experiment_id"] == "X88")
        self.assertEqual(x88["registration_kind"], "retrospective")
        x88["protocol_commit"] = "0" * 40
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        self.assertTrue(any("X88: new experiments" in e for e in validate(self.root)))

    def test_later_retrospective_row_is_not_exempt(self):
        path = self.root / "data" / "preregistrations.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        row = next(row for row in rows if row["experiment_id"] == "X89")
        row["registration_kind"] = "retrospective"
        row["frozen_hash"] = payload_hash(row)
        path.write_text("".join(json.dumps(r) + "\n" for r in rows))
        self.assertTrue(any("X89: new experiments" in e for e in validate(self.root)))

    def test_results_predate_prereg(self):
        path = self.root / "data" / "preregistrations.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        target = next(row for row in rows if row["experiment_id"] == "X83")
        target["registered_at"] = "2099-01-01T00:00:00Z"
        target["frozen_hash"] = payload_hash(target)
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        # Only fires if a run exists; if X82 is still planned, add a fake started run via experiments.
        experiments = [json.loads(line) for line in (self.root / "data" / "experiments.jsonl").read_text().splitlines()]
        runs = [json.loads(line) for line in (self.root / "data" / "runs.jsonl").read_text().splitlines()]
        x83 = next(row for row in experiments if row["id"] == "X83")
        if not x83.get("run_ids"):
            self.skipTest("X83 run not yet recorded")
        errors = validate(self.root)
        self.assertTrue(any("predate preregistration" in error for error in errors), errors)


class EvidenceGradeTests(unittest.TestCase):
    def test_heldout_verified_is_b(self):
        from tools.evidence import grade_finding

        experiment = {"status": "heldout_completed"}
        run = {
            "status": "completed",
            "split": "externally_authored_fixed_test",
            "verification": "independently rescore predictions",
            "seeds": [42],
            "uncertainty": "one split, one seed",
        }
        self.assertEqual(grade_finding(experiment, run), "B")

    def test_failed_replication_is_f(self):
        from tools.evidence import grade_finding

        experiment = {"status": "heldout_completed"}
        run = {"status": "completed", "split": "heldout", "verification": "independent audit", "seeds": [1, 2, 3]}
        self.assertEqual(grade_finding(experiment, run, {"verdict": "failed"}), "F")
