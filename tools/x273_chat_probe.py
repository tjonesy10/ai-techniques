"""X273: frozen disjoint public questions, bounded native template generation."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
from tools.x271_model_probe import STATES, ROOT
from tools.x272_openbook_probe import read, options, digest, SALT
SALT_NEW="x273-format-12-v1:"
ARMS=("direct","instruction","chat")
INSTRUCTION="Choose the best answer. Respond with exactly one letter A, B, C or D. "
# Literal single-user no-thinking expansion of the tested GGUF templates (not
# vendor API or arbitrary multi-turn renderer). See protocol.
def render(backend, question, arm):
    if arm=="direct": return question+" Answer:"
    content=INSTRUCTION+question
    if arm=="instruction": return content+" Answer:"
    if backend=="dory1":
        return "<|im_start|>system\n<|im_end|>\n<|im_start|>user\n"+content+"<|im_end|>\n<|im_start|>assistant\n<think></think>"
    if backend=="inkling3":
        return "<|message_system|><|content_text|>Thinking effort level: 0<|end_message|><|message_user|><|content_text|>"+content+"<|end_message|>"
    raise ValueError(backend)
def prepare(src,out,backend):
    rows=read(src,"additional-test",["id","question_stem","choices"])
    old={r["id"] for r in sorted(rows,key=lambda r:digest(SALT+r["id"]))[:24]}
    new=sorted((r for r in rows if r["id"] not in old),key=lambda r:digest(SALT_NEW+r["id"]))[:12]
    assert len(rows)==500 and len(new)==12
    manifest=[]; inputs=[]
    for i,r in enumerate(new):
        q=" ".join(r["question_stem"].split())+" "+" ".join(options(r).split())
        for arm in ARMS[i%3:]+ARMS[:i%3]:
            prompt=render(backend,q,arm); key=f"{i:02d}-{arm}"
            inputs.append(key+"\t"+prompt.encode().hex())
            manifest.append({"key":key,"source_id":r["id"],"prompt_sha256":digest(prompt)})
    (out/(backend+".inputs.tsv")).write_text("\n".join(inputs)+"\n")
    (out/(backend+".manifest.json")).write_text(json.dumps(manifest,indent=2)+"\n")
def run(workspace,out,backend):
    family,filename,rev,sha,loops=STATES[backend]
    runtime=workspace/family/"llama.cpp"; weights=workspace/family/filename
    assert subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()==rev
    with weights.open("rb") as f: assert hashlib.file_digest(f,"sha256").hexdigest()==sha
    lib=runtime/"build/bin"; exe=out/(backend+".bin")
    subprocess.run(["g++","-O2","-std=c++17","-I",str(runtime/"include"),"-I",str(runtime/"ggml/include"),
        str(ROOT/"tools/x273_chat_probe.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),
        "-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True)
    harness="""import json, subprocess, sys, resource, time
exe,weights,loops,inp,out,log=sys.argv[1:]
t=time.perf_counter()
with open(inp) as f, open(out,'w') as g, open(log,'w') as h:
    try: rc=subprocess.run([exe,weights,loops],stdin=f,stdout=g,stderr=h,timeout=900).returncode
    except subprocess.TimeoutExpired: rc=124
r=resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps({'exit':rc,'wall_s':time.perf_counter()-t,'cpu_s':r.ru_utime+r.ru_stime,'peak_rss_kib':r.ru_maxrss}))
sys.exit(rc)
"""
    p=subprocess.run([sys.executable,"-c",harness,str(exe),str(weights),str(loops),str(out/(backend+".inputs.tsv")),
        str(out/(backend+".tsv")),str(out/(backend+".log"))],capture_output=True,text=True)
    (out/(backend+".receipt.json")).write_text(p.stdout)
    print(backend,p.stdout,p.stderr,flush=True)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    for backend in ("dory1","inkling3"):
        prepare(a.source,a.output,backend);run(a.workspace,a.output,backend)
if __name__=="__main__": main()
