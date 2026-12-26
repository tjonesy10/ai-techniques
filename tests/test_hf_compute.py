import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from tools.hf_compute import load_request, plan, quote, submit


def read_request(**changes):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "request.json"
        req = {"request_id": "test-l4", "mode": "dry-run", "workload": "cuda-smoke",
               "flavor": "l4x1", "timeout_seconds": 600, "max_estimated_usd": "0.20"}
        req.update(changes)
        path.write_text(json.dumps(req))
        return load_request(path)


class TestHFCompute(unittest.TestCase):
    def test_dry_run_default(self):
        self.assertEqual(plan(read_request())["estimated_usd"], "0.16")

    def test_block_unreviewed_parameters(self):
        for changes in [
            {"command": ["sh"]}, {"flavor": "h200x8"}, {"workload": "arbitrary"},
            {"timeout_seconds": 601}, {"timeout_seconds": True},
            {"max_estimated_usd": "1.00"}, {"max_estimated_usd": "NaN"},
            {"request_id": "../bad"}, {"mode": "run"},
        ]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                read_request(**changes)

    def test_live_cost_guard(self):
        with self.assertRaises(ValueError):
            quote(read_request(), "0.02")

    def api(self):
        api = Mock()
        api.list_jobs.return_value = []
        api.list_jobs_hardware.return_value = [SimpleNamespace(
            name="l4x1", unit_label="minute", unit_cost_usd="0.013333", availability="available")]
        api.run_job.return_value = SimpleNamespace(id="job-1", url="https://huggingface.co/jobs/tjonesy10/job-1")
        api.inspect_job.return_value = SimpleNamespace(status=SimpleNamespace(stage="COMPLETED"))
        api.fetch_job_logs.return_value = ["completed"]
        return api

    def test_dry_run_never_submits(self):
        api = self.api()
        with self.assertRaises(ValueError):
            submit(read_request(), api)
        api.run_job.assert_not_called()

    def test_duplicate_never_submits(self):
        api = self.api()
        api.list_jobs.return_value = [object()]
        with self.assertRaises(ValueError):
            submit(read_request(mode="submit"), api)
        api.run_job.assert_not_called()

    def test_missing_or_expensive_live_quote_never_submits(self):
        for hardware in [[], [SimpleNamespace(name="l4x1", unit_label="minute",
                     unit_cost_usd="0.10", availability="available")]]:
            api = self.api()
            api.list_jobs_hardware.return_value = hardware
            with self.assertRaises(ValueError):
                submit(read_request(mode="submit"), api)
            api.run_job.assert_not_called()

    def test_success_no_secret_forwarding_and_one_attempt(self):
        api = self.api()
        logs = []
        self.assertEqual(submit(read_request(mode="submit"), api, sleep=lambda _: None,
                                emit=logs.append), "job-1")
        kwargs = api.run_job.call_args.kwargs
        self.assertEqual(kwargs["attempts"], 1)
        self.assertEqual(kwargs["timeout"], 600)
        self.assertEqual(kwargs["scheduling_timeout"], 120)
        self.assertNotIn("secrets", kwargs)
        self.assertNotIn("env", kwargs)
        api.run_job.assert_called_once()
        api.cancel_job.assert_not_called()
        self.assertIn("completed", logs)

    def test_ambiguous_submission_never_retries(self):
        api = self.api()
        api.run_job.side_effect = TimeoutError("submit response lost")
        with self.assertRaises(TimeoutError):
            submit(read_request(mode="submit"), api)
        api.run_job.assert_called_once()

    def test_poll_failure_requests_cancellation(self):
        api = self.api()
        api.inspect_job.side_effect = RuntimeError("connection lost")
        with self.assertRaises(RuntimeError):
            submit(read_request(mode="submit"), api, emit=lambda _: None)
        api.cancel_job.assert_called_once_with(job_id="job-1", namespace="tjonesy10")

    def test_error_terminal_is_not_success(self):
        api = self.api()
        api.inspect_job.return_value.status.stage = "ERROR"
        with self.assertRaises(RuntimeError):
            submit(read_request(mode="submit"), api, emit=lambda _: None)
        api.cancel_job.assert_not_called()

    def test_poll_limit_requests_cancellation(self):
        api = self.api()
        api.inspect_job.return_value.status.stage = "RUNNING"
        with self.assertRaises(TimeoutError):
            submit(read_request(mode="submit"), api, sleep=lambda _: None, emit=lambda _: None)
        api.cancel_job.assert_called_once()


if __name__ == "__main__":
    unittest.main()
