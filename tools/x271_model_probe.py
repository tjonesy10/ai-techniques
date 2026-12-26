"""Run both local model backends with a frozen shared fixture."""
import argparse
import hashlib
import json
import subprocess
import time
import resource
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATES = {
    "dory1": ("dory", "dory-q4.gguf", "c7a2009584dce855eb7dece379010e89f1ceb521", "ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c", 1),
    "dory4": ("dory", "dory-q4.gguf", "c7a2009584dce855eb7dece379010e89f1ceb521", "ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c", 4),
    "inkling3": ("inkling", "inkling-iq1s.gguf", "9835ebd03ce75497e8c6ab04397d1ef4a5c47ebe", "17a7ff34acb0e1fe878309962458e0633172c7f93ffe3b1c4f5f6b317dc317db", 0),
}

def prompt(task, example):
    options = " ".join(f"{key}) {x}" for key,x in zip("ABCD",task["choices"]))
    return (example+" " if example else "") + task["question"]+" "+options+" Answer:"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--workspace",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--backend",choices=STATES,required=True)
    a=p.parse_args()
    family,filename,rev,sha,loops=STATES[a.backend]
    runtime=a.workspace/family/"llama.cpp"; weights=a.workspace/family/filename
    if subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()!=rev:
        raise ValueError("runtime mismatch")
    with weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=sha:
            raise ValueError("weight mismatch")
    out=a.output; out.mkdir(parents=True,exist_ok=True)
    binary=out/(a.backend+".bin")
    lib=runtime/"build/bin"
    subprocess.run(["g++","-O2","-std=c++17","-I",str(runtime/"include"),"-I",str(runtime/"ggml/include"),
        str(ROOT/"tools/model_probe.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),
        "-lllama","-lggml","-lggml-base","-pthread","-o",str(binary)],check=True)
    tasks=json.loads((ROOT/"benchmarks/x271/tasks.json").read_text())
    examples=json.loads((ROOT/"benchmarks/x271/examples.json").read_text())
    rows=[]
    for i,task in enumerate(tasks):
        for arm in (("direct","example") if i%2==0 else ("example","direct")):
            rows.append(task["id"]+"-"+arm+"\t"+prompt(task,examples[task["group"]] if arm=="example" else ""))
    inp="\n".join(rows)+"\n"
    (out/(a.backend+".inputs.tsv")).write_text(inp)
    # Separate child process measures inference peak (compiler excluded).
    harness="""import json, subprocess, sys, resource, time
binary, weights, loops, inp, out, log = sys.argv[1:]
t=time.perf_counter()
with open(inp) as f, open(out,'w') as g, open(log,'w') as h:
    try:
        rc=subprocess.run([binary,weights,loops],stdin=f,stdout=g,stderr=h,timeout=600).returncode
    except subprocess.TimeoutExpired:
        rc=124
r=resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps({'exit':rc,'wall_s':time.perf_counter()-t,'cpu_s':r.ru_utime+r.ru_stime,'peak_rss_kib':r.ru_maxrss}))
sys.exit(rc)
"""
    import sys
    proc=subprocess.run([sys.executable,"-c",harness,str(binary),str(weights),str(loops),
        str(out/(a.backend+".inputs.tsv")),str(out/(a.backend+".tsv")),str(out/(a.backend+".log"))],capture_output=True,text=True)
    (out/(a.backend+".receipt.json")).write_text(proc.stdout)
    print(a.backend,proc.stdout,proc.stderr,flush=True)
    raise SystemExit(proc.returncode)
if __name__=="__main__":
    main()
