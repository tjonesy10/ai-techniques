"""Frozen Dory single-token depth comparison; all labels stay out of generator."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from tools.x271_model_probe import STATES,ROOT
from tools.x272_openbook_probe import read,options,digest,SALT
from tools.x273_chat_probe import SALT_NEW
from tools.x274_final_probe import NEW_SALT
NEW="x275-depth-36-v1:"
def prepare(src,out):
    rows=read(src,"additional-test",["id","question_stem","choices"])
    assert len(rows)==len({r["id"] for r in rows})==500
    old=set()
    for salt,n in ((SALT,24),(SALT_NEW,12),(NEW_SALT,8)):
        old.update(r["id"] for r in sorted((r for r in rows if r["id"] not in old),key=lambda r:digest(salt+r["id"]))[:n])
    new=sorted((r for r in rows if r["id"] not in old),key=lambda r:digest(NEW+r["id"]))[:36]
    assert len(new)==36 and len(old)==44
    manifest=[];shallow=[];deep=[]
    for i,r in enumerate(new):
        split="cal" if i<12 else "test"
        key=f"{split}-{i:02d}"
        p=" ".join(r["question_stem"].split())+" "+" ".join(options(r).split())+" Answer:"
        line=key+"\t"+p
        shallow.append(line)
        if split=="test":deep.append(line)
        manifest.append({"key":key,"source_id":r["id"],"prompt_sha256":digest(p)})
    for name,rows in (("dory1",shallow),("dory4",deep)):
        (out/(name+".inputs.tsv")).write_text("\n".join(rows)+"\n")
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
def run(workspace,out,backend):
    family,filename,rev,sha,loops=STATES[backend]
    runtime=workspace/family/"llama.cpp";weights=workspace/family/filename
    assert subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()==rev
    with weights.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==sha
    lib=runtime/"build/bin";exe=out/(backend+".bin")
    subprocess.run(["g++","-O2","-std=c++17","-I",str(runtime/"include"),"-I",str(runtime/"ggml/include"),
        str(ROOT/"tools/x275_depth_probe.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),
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
    (out/(backend+".receipt.json")).write_text(p.stdout); print(backend,p.stdout,p.stderr,flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    prepare(a.source,a.output)
    for b in ("dory1","dory4"):run(a.workspace,a.output,b)
if __name__=="__main__":main()
