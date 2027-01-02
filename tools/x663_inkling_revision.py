"""Actual Inkling inference on the immutable X655 development inputs."""
import hashlib, json, math, os, resource, subprocess, sys, time
from pathlib import Path
from tools.x271_model_probe import STATES
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"runs/X655-dev-001"
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def write(p,o):p.write_text(json.dumps(o,sort_keys=True,indent=2,allow_nan=False)+"\n")
def execute(out,workspace):
    family,name,revision,sha,_=STATES["inkling3"]
    rt=workspace/family/"llama.cpp"; model=workspace/family/name
    assert digest(model)==sha
    assert subprocess.check_output(["git","-C",str(rt),"rev-parse","HEAD"],text=True).strip()==revision
    out.mkdir(parents=True,exist_ok=True)
    inp=SOURCE/"inputs.tsv"; probe=out/"probe"; lib=rt/"build/bin"
    t=time.monotonic()
    subprocess.run(["g++","-O2","-std=c++17","-I",str(rt/"include"),"-I",str(rt/"ggml/include"),str(ROOT/"tools/x655_revision_probe.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),"-lllama","-lggml","-lggml-base","-pthread","-o",str(probe)],check=True)
    link=time.monotonic()-t; b=resource.getrusage(resource.RUSAGE_CHILDREN); t=time.monotonic()
    raw=out/"raw.tsv"
    with inp.open() as i, raw.open("w") as o, (out/"log.txt").open("w") as e:
        try: rc=subprocess.run([str(probe),str(model),"0"],stdin=i,stdout=o,stderr=e,timeout=600,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CPU,(3600,3600)),env={"PATH":"/usr/bin:/bin:/usr/local/bin","HOME":"/tmp","TMPDIR":"/tmp","LANG":"C.UTF-8"}).returncode
        except subprocess.TimeoutExpired:rc=124
    a=resource.getrusage(resource.RUSAGE_CHILDREN)
    write(out/"process.json",dict(exit_code=rc,cpu_s=a.ru_utime+a.ru_stime-b.ru_utime-b.ru_stime,wall_s=time.monotonic()-t,peak_child_rss_kib=a.ru_maxrss,link_wall_s=link,raw_sha256=digest(raw),input_sha256=digest(inp),probe_sha256=digest(probe),weight_sha256=sha,runtime_rev=revision,loop_override=0))
def score(out):
    manifest=json.loads((SOURCE/"manifest.json").read_text());tasks=json.loads((SOURCE/"contracts.json").read_text())
    ms={r["id"]:r for r in manifest}
    assert len(ms)==24 and len(tasks)==12
    proc=json.loads((out/"process.json").read_text()); raw=out/"raw.tsv"
    assert proc["raw_sha256"]==digest(raw) and proc["input_sha256"]==digest(SOURCE/"inputs.tsv")
    assert (proc["runtime_rev"],proc["weight_sha256"])==STATES["inkling3"][2:4] and proc["loop_override"]==0
    for line in (SOURCE/"inputs.tsv").read_text().splitlines():
        pid,count,prompt=line.split("\t",2)
        assert count=="4" and hashlib.sha256(prompt.encode()).hexdigest()==ms[pid]["prompt_sha256"]
    pred={}
    for line in raw.read_text().splitlines():
        if line.startswith("LOAD\t"):continue
        pid,n,native,choice,cpu,wall,*logits=line.split("\t")
        z=list(map(float,logits))
        assert pid in ms and pid not in pred and 0<int(n)<=1024 and len(z)==6
        assert all(map(math.isfinite,z+[float(cpu),float(wall)]))
        assert choice in "ABCD" and z["ABCD".index(choice)]==max(z[:4])
        pred[pid]=dict(choice=choice,tokens=int(n),cpu_s=float(cpu),wall_s=float(wall),logits=z,native_sha256=hashlib.sha256(bytes.fromhex(native)).hexdigest())
    assert proc["exit_code"]!=0 or len(pred)==24
    rows=[]
    for m in manifest:
        t=tasks[m["task"]];p=pred.get(m["id"]); target=t["target"];selected=m["options"]["ABCD".index(p["choice"])] if p else None
        rows.append(dict(id=m["id"],task=m["task"],target=target,selected=selected,correct=selected==target,wrong_nonhold=selected not in (None,"HOLD") and selected!=target,equal_wrong=target!="HOLD" and selected not in (None,"HOLD",target),**(p or {})))
    both=sum(all(r["correct"] for r in rows if r["task"]==i) for i in range(12))
    wrong=sum(r["wrong_nonhold"] for r in rows)
    result=dict(actual_forwards=len(pred),both_correct=both,correct=sum(r["correct"] for r in rows),wrong_nonhold=wrong,equal_wrong=sum(r["equal_wrong"] for r in rows),qualification=proc["exit_code"]==0 and len(pred)==24 and both>=9 and wrong==0,cpu_per_both=proc["cpu_s"]/both if both else None,process=proc,rows=rows)
    write(out/"score.json",result)
if __name__=="__main__":
    op=sys.argv[1];out=Path(sys.argv[2])
    if op=="execute":execute(out,Path(sys.argv[3]))
    elif op=="score":score(out)
    else:raise ValueError(op)
