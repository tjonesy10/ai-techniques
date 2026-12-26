"""Minimal text-only CPU execution check using pinned local inputs."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REV = "9835ebd03ce75497e8c6ab04397d1ef4a5c47ebe"
SHA = "17a7ff34acb0e1fe878309962458e0633172c7f93ffe3b1c4f5f6b317dc317db"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    runtime, weights, out = (p.resolve() for p in (args.runtime, args.weights, args.output))
    if subprocess.check_output(["git", "-C", str(runtime), "rev-parse", "HEAD"], text=True).strip() != REV:
        raise SystemExit("unexpected runtime revision")
    with weights.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA:
            raise SystemExit("unexpected weights")
    out.mkdir(parents=True, exist_ok=True)
    source = (runtime / "examples/simple/simple.cpp").read_text()
    original = "ctx_params.n_ctx = n_prompt + n_predict - 1;"
    assert source.count(original) == 1
    source = source.replace(original,
        "ctx_params.n_ctx = 512;\n    ctx_params.n_threads = 6;\n    ctx_params.n_threads_batch = 6;")
    (out / "smoke.cpp").write_text(source)
    (out / "LICENSE.llama.cpp").write_text((runtime / "LICENSE").read_text())
    bin_dir = runtime / "build/bin"
    exe = out / "inkling-smoke"
    subprocess.run(["g++", "-O2", "-std=c++17", "-I", str(runtime / "include"),
        "-I", str(runtime / "ggml/include"), str(out / "smoke.cpp"), "-L", str(bin_dir),
        "-Wl,-rpath," + str(bin_dir), "-lllama", "-lggml", "-lggml-base", "-pthread",
        "-o", str(exe)], check=True)
    cmd = [str(exe), "-m", str(weights), "-n", "8", "-ngl", "0", "The capital of France is"]
    harness = """import json, resource, subprocess, sys, time
out, log, *cmd = sys.argv[1:]
t = time.perf_counter()
status = 'completed'
with open(out, 'w') as f, open(log, 'w') as g:
    try:
        p = subprocess.run(cmd, stdout=f, stderr=g, timeout=180)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        status, rc = 'timeout', 124
r = resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps({'status':status,'exit':rc,'elapsed_s':time.perf_counter()-t,'peak_rss_kib':r.ru_maxrss,'cpu_s':r.ru_utime+r.ru_stime}))
sys.exit(rc)
"""
    result = subprocess.run([sys.executable, "-c", harness, str(out / "smoke.out"),
        str(out / "smoke.log"), *cmd], capture_output=True, text=True)
    (out / "smoke.receipt").write_text(result.stdout + result.stderr)
    print(result.stdout, end="")
    print((out / "smoke.out").read_text(errors="replace"))
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
