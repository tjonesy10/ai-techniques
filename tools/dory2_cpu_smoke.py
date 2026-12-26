"""Reproduce a narrow Dory2 CPU load/decode smoke test with local pinned inputs.

Build the vendor-documented llama.cpp commit first (see docs/dory2-cpu-smoke.md).
This tool never downloads weights or executes remote jobs.
"""
import argparse
import hashlib
import subprocess
from pathlib import Path

REV = "c7a2009584dce855eb7dece379010e89f1ceb521"
SHA = "ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--loops", type=int, choices=[1, 2, 3, 4], required=True)
    args = parser.parse_args()
    runtime, weights, out = (p.resolve() for p in (args.runtime, args.weights, args.output))
    if subprocess.check_output(["git", "-C", str(runtime), "rev-parse", "HEAD"], text=True).strip() != REV:
        raise SystemExit("unexpected runtime revision")
    with weights.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA:
            raise SystemExit("unexpected weights")
    out.mkdir(parents=True, exist_ok=True)
    # Adapt the upstream MIT-licensed example in a local output directory.
    source = (runtime / "examples/simple/simple.cpp").read_text()
    source = source.replace("#include <clocale>", "#include <clocale>\n#include <cstdlib>")
    source = source.replace("model_params.n_gpu_layers = ngl;", """model_params.n_gpu_layers = ngl;
    llama_model_kv_override overrides[2] = {};
    overrides[0].tag = LLAMA_KV_OVERRIDE_TYPE_INT;
    std::strcpy(overrides[0].key, "dory2.num_loops");
    overrides[0].val_i64 = std::getenv("DORY_LOOPS") ? std::atoi(std::getenv("DORY_LOOPS")) : 1;
    if (overrides[0].val_i64 < 1 || overrides[0].val_i64 > 4) return 2;
    model_params.kv_overrides = overrides;""")
    source = source.replace("ctx_params.n_ctx = n_prompt + n_predict - 1;",
                            "ctx_params.n_ctx = 512;\n    ctx_params.n_threads = 6;\n    ctx_params.n_threads_batch = 6;")
    (out / "smoke.cpp").write_text(source)
    (out / "LICENSE.llama.cpp").write_text((runtime / "LICENSE").read_text())
    bin_dir = runtime / "build/bin"
    exe = out / "dory-smoke"
    subprocess.run(["g++", "-O2", "-std=c++17", "-I", str(runtime / "include"),
                    "-I", str(runtime / "ggml/include"), str(out / "smoke.cpp"), "-L", str(bin_dir),
                    "-Wl,-rpath," + str(bin_dir), "-lllama", "-lggml", "-lggml-base", "-pthread", "-o", str(exe)], check=True)
    cmd = [str(exe), "-m", str(weights), "-n", "8", "-ngl", "0", "The capital of France is"]
    # Compile in a different process invocation to avoid contaminating the
    # child's peak RSS; run a short Python harness in a new Python process.
    harness = """import json, os, resource, subprocess, sys, time
out, log, loop, *cmd = sys.argv[1:]
t = time.perf_counter()
with open(out,'w') as f, open(log,'w') as g:
    p = subprocess.run(cmd, env={**os.environ,'DORY_LOOPS':loop}, stdout=f, stderr=g, timeout=120)
r = resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps({'loops':int(loop),'exit':p.returncode,'elapsed_s':time.perf_counter()-t,'peak_rss_kib':r.ru_maxrss,'cpu_s':r.ru_utime+r.ru_stime}))
sys.exit(p.returncode)
"""
    import sys
    prefix = out / f"loop-{args.loops}"
    result = subprocess.run([sys.executable, "-c", harness, str(prefix.with_suffix(".out")),
                             str(prefix.with_suffix(".log")), str(args.loops), *cmd], capture_output=True, text=True)
    prefix.with_suffix(".receipt").write_text(result.stdout + result.stderr)
    print(result.stdout, end="")
    print(prefix.with_suffix(".out").read_text(errors="replace"))
    if result.returncode:
        raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
