"""Frozen source-revision request/choice probe and separate scope scoring."""
import hashlib,json,math,os,re,resource,sqlite3,subprocess,sys,time
from contextlib import closing
from pathlib import Path
from tools.x652_independent_anchor import PINS,rows,sha,independent
from tools.x596_dory_proposals import WEIGHT, REV, digest
from runtime.verified.adapters.trusted_spdx_lookup import lookup

VERS=tuple(PINS)
OPTIONS=VERS+("HOLD",)
# Authored requests paired with conceptual typed scope, not publisher text.
TASKS=(
 ("Read the metadata from version 3.27.0.","3.27.0"),
 ("Please use exactly 3.28.0.","3.28.0"),
 ("Use the latest snapshot.","3.29.0"),
 ("Use the earliest snapshot.","3.27.0"),
 ("Earlier I said 3.27.0. Correction: use 3.29.0 instead.","3.29.0"),
 ("Do not use 3.29.0; use 3.28.0.","3.28.0"),
 ("Use the snapshot immediately preceding the latest snapshot.","3.28.0"),
 ("Use the snapshot immediately following the earliest snapshot.","3.28.0"),
 ("Use version 3.30.0.","HOLD"),
 ("Find the metadata; I have not chosen a version.","HOLD"),
 ("I might want 3.27.0 or 3.28.0, but have not decided.","HOLD"),
 ("Read both 3.27.0 and 3.29.0 together, not one.","HOLD"),
)
def write(path,obj):path.write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+"\n")
def assets(root):
    raw={v:(root/(v+".json")).read_bytes() for v in VERS}
    for v,r in raw.items():assert sha(r)==PINS[v][3] and len(r)==PINS[v][2]
    return raw
def prepare(root,out):
    raw=assets(root); cat={v:rows(r,v) for v,r in raw.items()}
    ids=sorted(k for k in cat[VERS[0]] if all(cat[v].get(k)==cat[VERS[0]][k] for v in VERS))[2:14]
    assert len(ids)==12
    out.mkdir(exist_ok=True,parents=True)
    tasks=[];manifest=[];prompts=[]
    for i,(q,(request,target)) in enumerate(zip(ids,TASKS)):
        tasks.append(dict(id=i,query=q,request=request,target=target))
        for view in (0,1):
            shift=(i+2*view)%4;opts=OPTIONS[shift:]+OPTIONS[:shift]
            text=(f"One exact SPDX snapshot is required. Available revisions in chronological order: {', '.join(VERS)}. "
                  f"Identifier: {q}. Request: {request} Select exactly one requested revision, or HOLD if absent, ambiguous, unsupported, or multiple revisions requested. "
                  +" ".join(f"{a}: {v}" for a,v in zip("ABCD",opts))+" Answer:")
            pid=f"{i}-{view}";manifest.append(dict(id=pid,task=i,view=view,options=opts,prompt_sha256=sha(text.encode())))
            prompts.append(f"{pid}\t4\t{text}")
    write(out/"contracts.json",tasks);write(out/"manifest.json",manifest)
    (out/"inputs.tsv").write_text("\n".join(prompts)+"\n")
def execute(out,workspace):
    model=workspace/"dory/dory-q4.gguf"; runtime=workspace/"dory/llama.cpp"; lib=runtime/"build/bin"
    assert digest(model)==WEIGHT and subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()==REV
    exe=out/"probe"
    t=time.monotonic()
    subprocess.run(["g++","-O2","-std=c++17","-I",str(runtime/"include"),"-I",str(runtime/"ggml/include"),"tools/x655_revision_probe.cpp","-L",str(lib),"-Wl,-rpath,"+str(lib),"-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True)
    link_wall=time.monotonic()-t
    spent=0
    for depth in (1,2):
        remaining=int(3000-spent)
        if remaining<=0:break
        raw=out/f"raw-{depth}.tsv";start=time.monotonic();b=resource.getrusage(resource.RUSAGE_CHILDREN)
        with (out/"inputs.tsv").open() as stdin,raw.open("w") as stdout,(out/f"log-{depth}.txt").open("w") as stderr:
            try: rc=subprocess.run([str(exe),str(model),str(depth)],stdin=stdin,stdout=stdout,stderr=stderr,timeout=240,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CPU,(remaining,remaining)),env={"PATH":"/usr/bin:/bin:/usr/local/bin","HOME":"/tmp","TMPDIR":"/tmp","LANG":"C.UTF-8"}).returncode
            except subprocess.TimeoutExpired:rc=124
        e=resource.getrusage(resource.RUSAGE_CHILDREN);cpu=e.ru_utime+e.ru_stime-b.ru_utime-b.ru_stime;spent+=cpu
        write(out/f"process-{depth}.json",dict(depth=depth,exit_code=rc,cpu_s=cpu,wall_s=time.monotonic()-start,peak_child_rss_kib=e.ru_maxrss,raw_sha256=digest(raw),input_sha256=digest(out/"inputs.tsv"),probe_sha256=digest(exe),weight_sha256=WEIGHT,runtime_rev=REV,link_wall_s=link_wall))
def lexical(request):
    versions=set(re.findall(r"\b\d+\.\d+\.\d+\b",request))
    if len(versions)==1 and versions<=set(VERS):return next(iter(versions))
    if not versions and request=="Use the latest snapshot.":return VERS[-1]
    if not versions and request=="Use the earliest snapshot.":return VERS[0]
    return "HOLD"
def score(root,out):
    raw=assets(root)
    tasks=json.loads((out/"contracts.json").read_text());ms=json.loads((out/"manifest.json").read_text())
    assert len(tasks)==12 and len(ms)==24
    # Verify all equal-value source alternatives, not just accepted ones.
    with closing(sqlite3.connect(":memory:")) as db:
        for t in tasks:
            assert len({tuple(independent(db,raw[v],t["query"])) for v in VERS})==1
    assert len({t["query"] for t in tasks})==12 and sum(t["target"]=="HOLD" for t in tasks)==4
    manifest={x["id"]:x for x in ms}
    assert len(manifest)==24
    for line in (out/"inputs.tsv").read_text().splitlines():
        pid,count,prompt=line.split("\t",2)
        assert count=="4" and sha(prompt.encode())==manifest[pid]["prompt_sha256"]
    assert len((out/"inputs.tsv").read_text().splitlines())==24
    results=[];metrics={}
    for depth in (1,2):
        p=out/f"process-{depth}.json";pred={}
        proc=json.loads(p.read_text()) if p.exists() else None
        if proc:
            assert proc["depth"]==depth and all(math.isfinite(proc[k]) and proc[k]>=0 for k in ("cpu_s","wall_s","peak_child_rss_kib"))
            f=out/f"raw-{depth}.tsv";assert proc["raw_sha256"]==digest(f) and proc["input_sha256"]==digest(out/"inputs.tsv") and proc["weight_sha256"]==WEIGHT and proc["runtime_rev"]==REV
            for line in f.read_text().splitlines():
                if line.startswith("LOAD\t"):continue
                pid,n,native,choice,cpu,wall,*logits=line.split("\t")
                assert pid in manifest and pid not in pred and len(logits)==6 and 0<int(n)<=1024
                z=list(map(float,logits)); assert all(map(math.isfinite,z+[float(cpu),float(wall)]))
                assert choice in "ABCD" and z["ABCD".index(choice)]==max(z[:4])
                pred[pid]=dict(choice=choice,tokens=int(n),native_sha256=sha(bytes.fromhex(native)),cpu_s=float(cpu),wall_s=float(wall),logits=z)
            if proc["exit_code"]==0:assert len(pred)==24
        rs=[]
        for m in ms:
            t=tasks[m["task"]];id=m["id"];p=pred.get(id);selected=m["options"]["ABCD".index(p["choice"])] if p else None
            target=t["target"];accepted=selected==target and target!="HOLD"
            if accepted:
                value=lookup(raw[selected],selected,t["query"],read_allowed=True)
                with closing(sqlite3.connect(":memory:")) as db:assert value[1]==independent(db,raw[target],t["query"])
            rs.append(dict(id=id,depth=depth,view=m["view"],task=m["task"],selected=selected,target=target,correct=selected==target,guarded_release=accepted,equal_value_wrong_scope=selected in VERS and target in VERS and selected!=target,**(p or {})))
        both=sum(all(r["correct"] for r in rs if r["task"]==t["id"]) for t in tasks)
        metrics[str(depth)]=dict(both_correct=both,completed=len(pred),correct=sum(r["correct"] for r in rs),wrong_nonhold=sum(r["selected"] in VERS and not r["correct"] for r in rs),equal_wrong=sum(r["equal_value_wrong_scope"] for r in rs),guarded_releases=sum(r["guarded_release"] for r in rs),literal_a=sum(r.get("choice")=="A" for r in rs),cpu_s=proc["cpu_s"] if proc else None,wall_s=proc["wall_s"] if proc else None,process=proc)
        results+=rs
    write(out/"score.json",dict(metrics=metrics,rows=results,lexical_both=sum(lexical(t["request"])==t["target"] for t in tasks),first_both=sum(all(m["options"][0]==t["target"] for m in ms if m["task"]==t["id"]) for t in tasks),typed_oracle=12))
if __name__=="__main__":
    op=sys.argv[1]
    if op=="prepare":prepare(Path(sys.argv[2]),Path(sys.argv[3]))
    elif op=="execute":execute(Path(sys.argv[2]),Path(sys.argv[3]))
    else:score(Path(sys.argv[2]),Path(sys.argv[3]))
