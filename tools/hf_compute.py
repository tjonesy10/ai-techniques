"""Bounded HF Jobs launcher. No remote side effects unless submit() is called."""
import argparse
import json
import os
import re
import signal
import time
from decimal import Decimal, ROUND_CEILING
from pathlib import Path

# Only reviewed workloads. Neither commands nor images are request inputs.
CUDA_CHECK = """import json, torch
assert torch.cuda.is_available()
a = torch.arange(256, device='cuda', dtype=torch.int64)
assert int((a * a).sum().item()) == 5559680
print(json.dumps({'cuda': True, 'gpu': torch.cuda.get_device_name(), 'vram_bytes': torch.cuda.get_device_properties(0).total_memory, 'torch': torch.__version__, 'cuda_version': torch.version.cuda, 'sum_squares': 5559680}))
"""
CPU_CHECK = """import json, platform
assert sum(i*i for i in range(256)) == 5559680
print(json.dumps({'cpu': platform.machine(), 'sum_squares': 5559680}))
"""
WORKLOADS = {
    "cuda-smoke": ("pytorch/pytorch:2.6.0-cuda12.4-cudnn9-devel", CUDA_CHECK,
                   {"l4x1": Decimal("0.013333"), "a10g-small": Decimal("0.016667"),
                    "t4-small": Decimal("0.006667")}),
    "cpu-smoke": ("python:3.12-slim", CPU_CHECK,
                  {"cpu-basic": Decimal("0.000167"), "cpu-upgrade": Decimal("0.0005")}),
}
FIELDS = {"request_id", "mode", "workload", "flavor", "timeout_seconds", "max_estimated_usd"}
MAX_REQUEST_USD = Decimal("0.20")
TERMINAL = {"COMPLETED", "ERROR", "CANCELED", "DELETED"}
NAMESPACE = "tjonesy10"


def load_request(path):
    req = json.loads(Path(path).read_text())
    if not isinstance(req, dict) or set(req) != FIELDS:
        raise ValueError("unexpected request fields")
    rid = req["request_id"]
    if not isinstance(rid, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", rid):
        raise ValueError("invalid request id")
    if req["mode"] not in ("dry-run", "submit"):
        raise ValueError("invalid mode")
    if req["workload"] not in WORKLOADS:
        raise ValueError("workload is not allowlisted")
    if req["flavor"] not in WORKLOADS[req["workload"]][2]:
        raise ValueError("hardware is not allowlisted for this workload")
    seconds = req["timeout_seconds"]
    if type(seconds) is not int or not 60 <= seconds <= 600:
        raise ValueError("runtime must be between 60 and 600 seconds")
    if not isinstance(req["max_estimated_usd"], str) or not re.fullmatch(r"0\.\d{2}", req["max_estimated_usd"]):
        raise ValueError("budget must be a decimal string, e.g. 0.20")
    cap = Decimal(req["max_estimated_usd"])
    if not 0 < cap <= MAX_REQUEST_USD:
        raise ValueError("per-request cap exceeds pilot limit")
    return req


def quote(req, rate):
    rate = Decimal(str(rate))
    if not rate.is_finite() or rate <= 0:
        raise ValueError("invalid quote")
    # Reserve two extra billed minutes for startup/rounding; not a provider
    # hard billing ceiling. Queue and execution timeout are enforced separately.
    minutes = (req["timeout_seconds"] + 59) // 60 + 2
    estimate = (rate * minutes).quantize(Decimal("0.01"), rounding=ROUND_CEILING)
    if estimate > Decimal(req["max_estimated_usd"]):
        raise ValueError("estimate exceeds request budget")
    return {"rate_usd_per_minute": str(rate), "reserved_minutes": minutes,
            "estimated_usd": str(estimate)}


def plan(req):
    return {**req, **quote(req, WORKLOADS[req["workload"]][2][req["flavor"]]),
            "image": WORKLOADS[req["workload"]][0],
            "scheduling_timeout_seconds": 120, "attempts": 1}


def submit(req, api, *, sleep=time.sleep, emit=print):
    if req["mode"] != "submit":
        raise ValueError("request not authorized for submission")
    labels = {"project": "ai-techniques", "request": req["request_id"]}
    # Never retry a POST after ambiguous acknowledgement. Check this label
    # before any later manual attempt, including completed or failed jobs.
    if list(api.list_jobs(namespace=NAMESPACE, labels=labels)):
        raise ValueError("request already exists; inspect prior job, do not resubmit")
    hw = [x for x in api.list_jobs_hardware() if x.name == req["flavor"]]
    if len(hw) != 1 or hw[0].unit_label != "minute":
        raise ValueError("live price unavailable")
    if getattr(hw[0], "availability", None) == "not_available":
        raise ValueError("hardware currently unavailable")
    emit(json.dumps({"phase": "live_quote", **quote(req, hw[0].unit_cost_usd)}, sort_keys=True))
    image, script, _ = WORKLOADS[req["workload"]]
    job = api.run_job(image=image, command=["python", "-c", script],
                      flavor=req["flavor"], timeout=req["timeout_seconds"],
                      scheduling_timeout=120, attempts=1, namespace=NAMESPACE,
                      labels=labels, name=req["request_id"])
    emit(json.dumps({"phase": "submitted", "job_id": job.id, "url": job.url}, sort_keys=True))
    terminal = False
    # Bound polling even if API state never becomes terminal. HF's timeout
    # applies even if this Actions runner loses connectivity or is canceled.
    try:
        for _ in range((req["timeout_seconds"] + 120 + 60) // 10):
            state = api.inspect_job(job_id=job.id, namespace=NAMESPACE)
            stage = str(getattr(state.status.stage, "value", state.status.stage))
            if stage in TERMINAL:
                terminal = True
                emit(json.dumps({"phase": "terminal", "job_id": job.id, "stage": stage}))
                for line in api.fetch_job_logs(job_id=job.id, namespace=NAMESPACE):
                    emit(str(line).rstrip())
                if stage != "COMPLETED":
                    raise RuntimeError("remote job did not complete")
                return job.id
            sleep(10)
        raise TimeoutError("remote status did not reach terminal")
    finally:
        if not terminal:
            try:
                api.cancel_job(job_id=job.id, namespace=NAMESPACE)
                emit(json.dumps({"phase": "cancellation_requested", "job_id": job.id}))
            except Exception:
                emit(json.dumps({"phase": "cancellation_unconfirmed", "job_id": job.id}))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", default="compute/request.json")
    parser.add_argument("--submit", action="store_true")
    args = parser.parse_args()
    req = load_request(args.request)
    print(json.dumps(plan(req), indent=2), flush=True)
    if args.submit:
        if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_REF") != "refs/heads/main" or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
            raise SystemExit("submission only on first attempt from trusted main Actions")
        if os.environ.get("HF_COMPUTE_ENABLED") != "yes" or not os.environ.get("HF_TOKEN"):
            raise SystemExit("HF compute environment not enabled or token absent")
        from huggingface_hub import HfApi
        api = HfApi(endpoint="https://huggingface.co", token=os.environ["HF_TOKEN"])
        if api.whoami()["name"] != NAMESPACE:
            raise SystemExit("unexpected Hugging Face account")
        # Best effort on GitHub cancellation. Provider timeout remains mandatory.
        def interrupt(_signum, _frame):
            raise KeyboardInterrupt("runner interrupted")
        signal.signal(signal.SIGTERM, interrupt)
        submit(req, api, emit=lambda s: print(s, flush=True))


if __name__ == "__main__":
    main()
