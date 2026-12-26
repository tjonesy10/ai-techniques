"""X274: compare explicit prefill and native bounded continuation on Inkling."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
from tools.x271_model_probe import STATES, ROOT
from tools.x272_openbook_probe import read, options, digest, SALT
from tools.x273_chat_probe import render, SALT_NEW

NEW_SALT="x274-final-8-v1:"
ARMS=("direct","prefill","native")
FINAL="<|message_model|><|content_text|>"
def prepare(src,out):
    rows=read(src,"additional-test",["id","question_stem","choices"])
    assert len(rows)==len({r["id"] for r in rows})==500
    old={r["id"] for r in sorted(rows,key=lambda r:digest(SALT+r["id"]))[:24]}
    old.update(r["id"] for r in sorted((r for r in rows if r["id"] not in old),key=lambda r:digest(SALT_NEW+r["id"]))[:12])
    selected=sorted((r for r in rows if r["id"] not in old),key=lambda r:digest(NEW_SALT+r["id"]))[:8]
    assert len(selected)==8 and len(old)==36
    manifest=[]; inputs=[]
    for i,r in enumerate(selected):
        q=" ".join(r["question_stem"].split())+" "+" ".join(options(r).split())
        for arm in ARMS[i%3:]+ARMS[:i%3]:
            p=render("inkling3",q,"direct" if arm=="direct" else "chat")
            if arm=="prefill": p+=FINAL
            key=f"{i:02d}-{arm}"
            inputs.append(key+"\t"+p.encode().hex())
            manifest.append({"key":key,"source_id":r["id"],"prompt_sha256":digest(p)})
    (out/"inputs.tsv").write_text("\n".join(inputs)+"\n")
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
def run(workspace,out):
    family,filename,rev,sha,loops=STATES["inkling3"]
    runtime=workspace/family/"llama.cpp"; weights=workspace/family/filename
    assert subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()==rev
    with weights.open("rb") as f: assert hashlib.file_digest(f,"sha256").hexdigest()==sha
    lib=runtime/"build/bin"; exe=out/"probe.bin"
    subprocess.run(["g++","-O2","-std=c++17","-I",str(runtime/"include"),"-I",str(runtime/"ggml/include"),
        str(ROOT/"tools/x274_final_probe.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),
        "-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True)
    harness="""import json, subprocess, sys, resource, time
exe,weights,loops,inp,out,log=sys.argv[1:]
t=time.perf_counter()
with open(inp) as f, open(out,'w') as g, open(log,'w') as h:
    try: rc=subprocess.run([exe,weights,loops],stdin=f,stdout=g,stderr=h,timeout=1200).returncode
    except subprocess.TimeoutExpired: rc=124
r=resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps({'exit':rc,'wall_s':time.perf_counter()-t,'cpu_s':r.ru_utime+r.ru_stime,'peak_rss_kib':r.ru_maxrss}))
sys.exit(rc)
"""
    p=subprocess.run([sys.executable,"-c",harness,str(exe),str(weights),str(loops),str(out/"inputs.tsv"),
        str(out/"outputs.tsv"),str(out/"runtime.log")],capture_output=True,text=True)
    (out/"receipt.json").write_text(p.stdout)
    print(p.stdout,p.stderr,flush=True)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    prepare(a.source,a.output);run(a.workspace,a.output)
if __name__=="__main__": main()
