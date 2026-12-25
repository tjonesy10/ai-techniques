"""Adversarial mutations on temporary copies of the published data."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tools.validate_corpus import validate

ROOT = Path(__file__).resolve().parents[1]


class TestCorpus(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        shutil.copytree(ROOT / "data", self.root / "data")

    def path(self, kind):
        return self.root / "data" / f"{kind}.jsonl"

    def mutate(self, kind, fn):
        p = self.path(kind)
        rows = [json.loads(line) for line in p.read_text().splitlines()]
        fn(rows)
        p.write_text("".join(json.dumps(row) + "\n" for row in rows))

    def assert_error(self, fragment):
        _, errors = validate(self.root)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_corpus(self):
        records, errors = validate(self.root)
        self.assertGreater(len(records), 0)
        self.assertEqual(errors, [])

    def test_malformed_json(self):
        with self.path("papers").open("a") as file:
            file.write("{\n")
        self.assert_error("invalid JSON")

    def test_duplicate_json_key(self):
        with self.path("runs").open("a") as file:
            file.write('{"id":"a","id":"b"}\n')
        self.assert_error("duplicate JSON key")

    def test_duplicate_id(self):
        self.mutate("questions", lambda rows: rows.append(rows[0]))
        self.assert_error("duplicate id")

    def test_dangling_reference(self):
        self.mutate("techniques", lambda rows: rows[0].update(paper_id="P-nonexistent"))
        self.assert_error("references missing id")

    def test_wrong_record_type(self):
        self.mutate("techniques", lambda rows: rows[0].update(paper_id="Q01"))
        self.assert_error("expected papers")

    def test_cross_paper_result(self):
        self.mutate("results", lambda rows: rows[0].update(paper_id=rows[1]["paper_id"]))
        self.assert_error("belongs to a different paper")

    def test_duplicate_revision(self):
        self.mutate("papers", lambda rows: rows.append(dict(rows[0], id="P-duplicate")))
        self.assert_error("duplicate arXiv revision")

    def test_wall_power_without_boundary(self):
        def change(rows):
            rows[0]["power"].update(average_wall_w=20, measurement_boundary=None)
        self.mutate("results", change)
        self.assert_error("reported power requires measurement boundary")

    def test_negative_power(self):
        self.mutate("results", lambda rows: rows[0]["power"].update(average_wall_w=-1))
        self.assert_error("nonnegative finite numeric")

    def test_orphan_run(self):
        with self.path("runs").open("a") as file:
            file.write(json.dumps({"id": "RUN-fake", "experiment_id": "X01", "status": "aborted"}) + "\n")
        self.assert_error("run is not referenced")

    def test_planned_run(self):
        with self.path("runs").open("a") as file:
            file.write(json.dumps({"id":"RUN-fake", "experiment_id":"X01", "status":"planned"}) + "\n")
        self.assert_error("not a plan")

    def test_missing_file(self):
        self.path("limitations").unlink()
        self.assert_error("limitations.jsonl")

    def test_uncontrolled_technique_layer(self):
        self.mutate("techniques", lambda rows: rows[0].update(layer="model architecture"))
        self.assert_error("controlled vocabulary")


if __name__ == "__main__":
    unittest.main()
