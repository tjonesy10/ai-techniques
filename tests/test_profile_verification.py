"""Behavior checks for the local diagnostic profiler."""
import tempfile
import unittest
from pathlib import Path

from tools.profile_verification import profile, STRUCTURAL, FULL


class TestProfiler(unittest.TestCase):
    def test_success_and_failure_do_not_hide_unrun_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            results = profile((
                ("pass", "-c", "print('ok')"),
                ("fail", "-c", "raise SystemExit(7)"),
                ("must-not-run", "-c", "raise AssertionError()"),
            ), root=root)
        self.assertEqual([r["status"] for r in results], ["passed", "failed", "not_run"])
        self.assertEqual(results[1]["exit_code"], 7)
        self.assertIsNone(results[2]["wall_seconds"])

    def test_timeout_is_not_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            results = profile((("slow", "-c", "import time; time.sleep(2)"),),
                              root=Path(tmp), timeout=0.1)
        self.assertEqual(results[0]["status"], "timeout")
        self.assertIsNone(results[0]["exit_code"])

    def test_structural_scope_remains_distinct(self):
        self.assertEqual(FULL[:-1], STRUCTURAL)
        self.assertEqual(FULL[-1][0], "unit")
        self.assertEqual(len(FULL), 8)


if __name__ == "__main__":
    unittest.main()
