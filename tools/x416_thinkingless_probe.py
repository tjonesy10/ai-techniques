"""Frozen X416 driver on the pinned community IQ1_S, no unreviewed code."""
import argparse
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import time

from tools.x271_model_probe import STATES, ROOT
from tools.inspect_inkling_thinkingless import EXPECTED

QUESTIONS = (
    "A bin held 7 bolts. Add 5, then remove 3. How many remain? A) 8 B) 9 C) 10 D) 12",
    "A job was scheduled for Monday. A later confirmed revision changes it to Thursday. What is its current day? A) Thursday B) Tuesday C) Monday D) Friday",
    "Every red crate is inspected. Crate R is red. What follows? A) R is blue B) Every crate is red C) R is inspected D) No crate is inspected",
    "The job may start only after both a signed permit and a safety check. The signed permit exists; no safety check information is available. What follows? A) Permit absent B) Both required checks passed C) Safety check definitely failed D) Need to confirm safety check",
)
ARMS=("base","control","target")
SEEDS=(42,43,44)
FINAL="<|message_model|><|content_text|>"
PREFIX="<|message_system|><|content_text|>Thinking effort level: 0.1<|end_message|><|message_user|><|content_text|>Choose the best answer. Respond with exactly one letter A, B, C or D. "

def prepare(out):
    rows=[]
    manifest=[]
    for i,q in enumerate(QUESTIONS):
        for j,seed in enumerate(SEEDS):
            shift=(i+j)%3
            for mode in ("prefill","native"):
                p=PREFIX+q+"<|end_message|>"+(FINAL if mode=="prefill" else "")
                for arm in ARMS[shift:]+ARMS[:shift]:
                    key=f"{i:02d}-{seed}-{mode}-{arm}"
                    rows.append(f"{key}\t{p.encode().hex()}")
                    manifest.append({"key":key,"prompt_sha256":hashlib.sha256(p.encode()).hexdigest()})
    (out/"inputs.tsv").write_text("\n".join(rows)+"\n")
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    assert len(rows)==72

def run(out,workspace,adapters):
    family,filename,rev,sha,loops=STATES["inkling3"]
    runtime=workspace/family/"llama.cpp"; weights=workspace/family/filename
    assert subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()==rev
    with weights.open("rb") as f: assert hashlib.file_digest(f,"sha256").hexdigest()==sha
    for filename,expected in EXPECTED.items():
        assert hashlib.sha256((adapters/filename).read_bytes()).hexdigest()==expected
    lib=runtime/"build/bin"; exe=out/"probe.bin"
    subprocess.run(["g++","-O2","-std=c++17","-I",str(runtime/"include"),"-I",str(runtime/"ggml/include"),
        str(ROOT/"tools/x416_thinkingless_probe.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),
        "-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True,timeout=90)
    start=time.perf_counter()
    before=resource.getrusage(resource.RUSAGE_CHILDREN)
    with (out/"inputs.tsv").open() as inp,(out/"outputs.tsv").open("w") as g,(out/"runtime.log").open("w") as h:
        try:
            rc=subprocess.run([str(exe),str(weights),str(adapters/"thinkingless_control.gguf"),str(adapters/"thinkingless_lora.gguf")],
                              stdin=inp,stdout=g,stderr=h,timeout=900).returncode
        except subprocess.TimeoutExpired: rc=124
    total=resource.getrusage(resource.RUSAGE_CHILDREN)
    receipt={"exit":rc,"wall_s":time.perf_counter()-start,
             "cpu_s":total.ru_utime+total.ru_stime-before.ru_utime-before.ru_stime,
             "peak_rss_kib":total.ru_maxrss}
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(receipt,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--workspace",type=Path,required=True);p.add_argument("--adapters",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    prepare(a.output);run(a.output,a.workspace,a.adapters)
