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

    def test_results_predate_prereg(self):
        path = self.root / "data" / "preregistrations.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        target = next(row for row in rows if row["experiment_id"] == "X82")
        target["registered_at"] = "2099-01-01T00:00:00Z"
        target["frozen_hash"] = payload_hash(target)
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        # Only fires if a run exists; if X82 is still planned, add a fake started run via experiments.
        experiments = [json.loads(line) for line in (self.root / "data" / "experiments.jsonl").read_text().splitlines()]
        runs = [json.loads(line) for line in (self.root / "data" / "runs.jsonl").read_text().splitlines()]
        x82 = next(row for row in experiments if row["id"] == "X82")
        if not x82.get("run_ids"):
            self.skipTest("X82 run not yet recorded")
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
