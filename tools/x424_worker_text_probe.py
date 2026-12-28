"""Real model proposals on frozen revision-aware text. No actions authorized by logits."""
import argparse
import hashlib
import json
import resource
import subprocess
import sys
import time
from pathlib import Path
from tools.x271_model_probe import STATES
from runtime.persistent_worker_text import current

ROOT=Path(__file__).resolve().parents[1]
def tasks():return json.loads((ROOT/"benchmarks/persistent_worker/text_tasks.json").read_text())
def prompt(case,arm):
    events=case["messages"] if arm=="full" else current(case["messages"])[1]
    context=" ".join(f"Revision {r}: {txt}" for r,txt in events)
    options=" ".join(f"{key}) {choice}" for key,choice in zip("ABCD",case["choices"]))
    return ("Choose the current report plan. Highest requirement revision is authoritative. "
            "If the latest requirements disagree or the site is unspecified, ask. "
            "Units means number of items, count means number of orders, amount means total revenue. "
            +context+" "+options+" Answer:")
def run(workspace,out,backend):
    family,name,rev,sha,loops=STATES[backend]
    rt=workspace/family/"llama.cpp"; weights=workspace/family/name
    if subprocess.check_output(["git","-C",str(rt),"rev-parse","HEAD"],text=True).strip()!=rev:raise ValueError("runtime identity")
    with weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=sha:raise ValueError("weights")
    out.mkdir(parents=True,exist_ok=True)
    exe=out/(backend+".bin");lib=rt/"build/bin"
    subprocess.run(["g++","-O2","-std=c++17","-I",str(rt/"include"),"-I",str(rt/"ggml/include"),
        str(ROOT/"tools/model_probe.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),"-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True)
    inputs=[];projection_start=time.process_time()
    for i,case in enumerate(tasks()):
        for arm in (("full","projected") if i%2==0 else ("projected","full")):
            inputs.append(case["id"]+"-"+arm+"\t"+prompt(case,arm))
    prep_cpu=time.process_time()-projection_start
    (out/(backend+".inputs.tsv")).write_text("\n".join(inputs)+"\n")
    child="""import sys,time,resource,json,subprocess
exe,weights,loops,inp,out,log=sys.argv[1:]
t=time.perf_counter()
status=0
with open(inp) as i,open(out,'w') as o,open(log,'w') as l:
    try:status=subprocess.run([exe,weights,loops],stdin=i,stdout=o,stderr=l,timeout=900).returncode
    except subprocess.TimeoutExpired:status=124
r=resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps(dict(exit=status,wall_s=time.perf_counter()-t,cpu_s=r.ru_utime+r.ru_stime,peak_rss_kib=r.ru_maxrss)))
sys.exit(status)
"""
    p=subprocess.run([sys.executable,"-c",child,str(exe),str(weights),str(loops),str(out/(backend+".inputs.tsv")),
        str(out/(backend+".tsv")),str(out/(backend+".log"))],capture_output=True,text=True)
    receipt=json.loads(p.stdout);receipt["prompt_projection_cpu_s"]=prep_cpu
    (out/(backend+".receipt.json")).write_text(json.dumps(receipt)+"\n")
    print(backend,receipt,flush=True);raise SystemExit(p.returncode)
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--workspace",type=Path,required=True);ap.add_argument("--output",type=Path,required=True);ap.add_argument("--backend",choices=("dory1","inkling3"),required=True)
    a=ap.parse_args();run(a.workspace,a.output,a.backend)
