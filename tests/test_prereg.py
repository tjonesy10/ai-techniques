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
        for rel in (
            "runs/X312-heldout-001/rows.jsonl",
            "runs/X313-retrospective-001/rows.jsonl",
            "runs/X313-retrospective-001/preregistration-frozen.json",
        ):
            dest = self.root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, dest)

    def test_published_preregistrations_validate(self):
        self.assertEqual(validate(self.root), [])

    def test_retroactive_correction_binds_classification_and_readouts(self):
        from tools.validate_prereg import validate_replay_corrections
        p = lambda f: [json.loads(x) for x in (self.root / "data" / f).read_text().splitlines()]
        corrected, errors = validate_replay_corrections(self.root, p("preregistrations.jsonl"), p("runs.jsonl"))
        self.assertEqual(errors, [])
        self.assertEqual(corrected["PRE-X313"]["registration_kind"], "retrospective")
        self.assertEqual(next(x for x in p("preregistrations.jsonl") if x["id"]=="PRE-X313")["registration_kind"], "contemporaneous")

    def test_delete_correction_fails_closed(self):
        (self.root / "data" / "preregistration_corrections.jsonl").unlink()
        self.assertTrue(any("PRE-X313: verified retrospective" in e for e in validate(self.root)))

    def test_correction_tamper_rejected(self):
        path = self.root / "data" / "preregistration_corrections.jsonl"
        orig=json.loads(path.read_text())
        for field, val in (("historical_hash", "0"*64), ("current_hash", "0"*64),
                           ("replay_receipt_sha256", "0"*64), ("source_receipt_sha256", "0"*64),
                           ("frozen_protocol_commit", "0"*40), ("recorded_at", "2000-01-01T00:00:00Z"),
                           ("source_run_id", orig["replay_run_id"]), ("schema", "arbitrary"),
                           ("frozen_payload_path", "../untrusted.json"), ("effective_registration_kind", "contemporaneous")):
            with self.subTest(field=field):
                path.write_text(json.dumps({**orig,field:val})+"\n")
                self.assertTrue(any("PRE-CORR-X313-001" in e for e in validate(self.root)))
        path.write_text(json.dumps(orig)+"\n"+json.dumps(orig)+"\n")
        self.assertTrue(any("duplicate correction id" in e for e in validate(self.root)))

    def test_changed_generation_rejected_even_if_receipt_rehashed(self):
        import hashlib
        path=self.root/"runs/X313-retrospective-001/rows.jsonl"
        rows=[json.loads(x) for x in path.read_text().splitlines()]
        rows[0]["raw_sha256"]="0"*64
        path.write_text("".join(json.dumps(x)+"\n" for x in rows))
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        cp=self.root/"data/preregistration_corrections.jsonl"
        c=json.loads(cp.read_text()); c["replay_receipt_sha256"]=digest;cp.write_text(json.dumps(c)+"\n")
        rp=self.root/"data/runs.jsonl"
        rr=[json.loads(x) for x in rp.read_text().splitlines()]
        next(r for r in rr if r["id"]==c["replay_run_id"])["metrics"]["receipt_sha256"]=digest
        rp.write_text("".join(json.dumps(x)+"\n" for x in rr))
        self.assertTrue(any("generation readout changed" in e for e in validate(self.root)))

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
