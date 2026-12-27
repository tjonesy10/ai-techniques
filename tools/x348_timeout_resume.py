"""Capacity-only continuation of X348 after a confirmed Inkling wall timeout.

Do not rerun measured rows, inspect their decisions, or alter prompts. Preserve
the original timed-out process and the follow-on process separately; merge only
after verifying exact input-key prefix and suffix.
"""
import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path
from tools.x271_model_probe import ROOT,STATES
from tools.x333_capacity_probe import extract_preflight
def merge_keys(expected,prefix,suffix):
    assert 0<len(prefix)<len(expected)
    assert prefix==expected[:len(prefix)] and suffix==expected[len(prefix):]
    assert len(set(expected))==len(expected)
def keys(path):
    lines=path.read_text().splitlines()
    assert lines and lines[0].startswith("LOAD\t")
    return [x.split("\t")[0] for x in lines[1:]]
def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path,required=True);a=p.parse_args()
    out=a.output;b="inkling3";receipt=json.loads((out/(b+".receipt.json")).read_text())
    assert receipt["exit"]==124,"only a confirmed capacity timeout qualifies"
    m=json.loads((ROOT/"runs/X348-heldout-001/prompt-manifest.json").read_text())
    expected=[r["key"] for r in m];inputs=(out/"inputs.tsv").read_text().splitlines()
    assert [x.split("\t")[0] for x in inputs]==expected
    for r,line in zip(m,inputs):
        _,mode,prompt=line.split("\t",2)
        assert mode=="2" and hashlib.sha256(prompt.encode()).hexdigest()==r["prompt_sha256"]
    prefix=keys(out/(b+".tsv"));merge_keys(expected,prefix,expected[len(prefix):])
    for ext in ("tsv","log","receipt.json","preflight.json"):
        f=out/(b+"."+ext);saved=out/(b+".initial."+ext);assert not saved.exists();saved.write_bytes(f.read_bytes())
    family,filename,rev,expected_sha,loops=STATES[b]
    runtime=a.workspace/family/"llama.cpp";weights=a.workspace/family/filename
    assert subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()==rev
    with weights.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==expected_sha
    source=(ROOT/"tools/model_probe_answerability.cpp").read_text()
    old="if(inputs.size()!=48)";assert source.count(old)==1
    source=source.replace(old,f"if(inputs.size()!={len(expected)-len(prefix)})")
    src=out/"inkling3.resume-probe.cpp";src.write_text(source)
    exe=out/"inkling3.resume.bin";lib=runtime/"build/bin"
    subprocess.run(["g++","-O2","-std=c++17","-I",str(runtime/"include"),"-I",str(runtime/"ggml/include"),str(src),"-L",str(lib),"-Wl,-rpath,"+str(lib),"-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True)
    residual=out/"inkling3.resume.inputs.tsv";residual.write_text("\n".join(inputs[len(prefix):])+"\n")
    harness="""import sys,resource,json,subprocess,time
exe,weights,loops,inp,out,log=sys.argv[1:]
t=time.perf_counter()
with open(inp) as f,open(out,'w') as g,open(log,'w') as h:
 try:rc=subprocess.run([exe,weights,loops],stdin=f,stdout=g,stderr=h,timeout=1200).returncode
 except subprocess.TimeoutExpired:rc=124
r=resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps(dict(exit=rc,wall_s=time.perf_counter()-t,cpu_s=r.ru_utime+r.ru_stime,peak_rss_kib=r.ru_maxrss)))
sys.exit(rc)
"""
    pr=subprocess.run([sys.executable,"-c",harness,str(exe),str(weights),str(loops),str(residual),str(out/(b+".resume.tsv")),str(out/(b+".resume.log"))],capture_output=True,text=True)
    (out/(b+".resume.receipt.json")).write_text(pr.stdout)
    if pr.returncode:raise SystemExit(pr.returncode)
    suffix=keys(out/(b+".resume.tsv"));merge_keys(expected,prefix,suffix)
    extract_preflight(out,b+".resume")
    pre0=json.loads((out/(b+".initial.preflight.json")).read_text());pre1=json.loads((out/(b+".resume.preflight.json")).read_text())
    assert [k for k,n in pre0]==expected and [k for k,n in pre1]==suffix
    assert all(dict(pre0)[k]==n for k,n in pre1)
    q=json.loads(pr.stdout);assert q["exit"]==0
    # Original header and exact prefix bytes plus suffix lines. Every row is
    # preserved; original and resumed load/timing headers remain archived.
    old_bytes=(out/(b+".initial.tsv")).read_bytes();new_bytes=(out/(b+".resume.tsv")).read_bytes()
    (out/(b+".tsv")).write_bytes(old_bytes+new_bytes.split(b"\n",1)[1])
    combined=dict(exit=0,wall_s=receipt["wall_s"]+q["wall_s"],cpu_s=receipt["cpu_s"]+q["cpu_s"],peak_rss_kib=max(receipt["peak_rss_kib"],q["peak_rss_kib"]),segments=[receipt,q],initial_rows=len(prefix),resumed_rows=len(suffix),resume_probe_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),combined_from_timeout=True)
    (out/(b+".receipt.json")).write_text(json.dumps(combined,indent=2)+"\n")
    assert keys(out/(b+".tsv"))==expected
    print(json.dumps(combined),flush=True)
if __name__=="__main__":main()
