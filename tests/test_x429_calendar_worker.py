import json
import tempfile
import unittest
from pathlib import Path
from tools.x429_calendar_worker import construct
from tools.x429_calendar_audit import reference


class CalendarWorkerTests(unittest.TestCase):
    def write(self, root, kind, rows):
        (root / "data" / (kind + ".jsonl")).write_text("".join(json.dumps(r) + "\n" for r in rows))

    def test_replay_change_removal_and_new_orphan(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "data").mkdir()
            a = {"id": "X1", "status": "completed", "run_ids": ["r1"]}
            b = {"id": "X2", "status": "planned", "run_ids": []}
            r = {"id": "r1", "experiment_id": "X1", "status": "completed"}
            self.write(root, "experiments", [a, b])
            self.write(root, "runs", [r])
            self.write(root, "preregistrations", [])
            old, n = construct(root, {}, True)
            self.assertEqual(n, 2)
            self.assertEqual(old, reference(root, {}))
            same, n = construct(root, old["rows"], True)
            self.assertEqual(n, 0)
            self.assertEqual(same["summary"]["added"], [])
            self.write(root, "experiments", [dict(a, status="aborted")])
            self.write(root, "runs", [r, dict(r, id="r2", experiment_id="X2")])
            new, n = construct(root, old["rows"], True)
            self.assertEqual(n, 1)
            self.assertEqual(new, reference(root, old["rows"]))
            self.assertEqual(new["summary"]["changed"], ["X1"])
            self.assertEqual(new["summary"]["removed"], ["X2"])
            self.assertEqual(new["orphan_runs"], ["r2"])
            self.write(root, "experiments", [a, a])
            with self.assertRaises(ValueError):
                construct(root, {}, True)
