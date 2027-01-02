"""Frozen QASC eight-choice Dory forwards; score only after committed receipts."""
import hashlib
import json
import math
import resource
import subprocess
import sys
import time
from pathlib import Path
from tools import x672_qasc_cohorts as q, x673_qasc_receipt as a
from tools.x271_model_probe import STATES
ROOT=Path(__file__).resolve().parents[1]
FROZEN=ROOT/"runs/X672-dev-001/manifest.json"
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def write(path,obj):path.write_text(json.dumps(obj,sort_keys=True,indent=2)+"\n")
def prepare(qroot,sroot,local):
    a.admit(FROZEN,qroot,sroot)
    rows=q.eligible(qroot,sroot)
    sel=[m for m in json.loads(FROZEN.read_text())["selected"] if m["cohort"]=="qualification"]
    views={};lines=[]
    for m in sel:
        for v in m["views"]:
            if v["condition"] not in ("both","none"):continue
            p,order=q.prompt(rows[m["id"]],v["condition"],v["reverse"])
            if hashlib.sha256(p.encode()).hexdigest()!=v["prompt_sha256"] or order!=v["order"]:raise ValueError("prompt")
            k=f'{m["id"]}-{v["condition"]}-{int(v["reverse"])}'
            views[k]={"row":m["id"],"condition":v["condition"],"order":order,"prompt_sha256":v["prompt_sha256"]}
            lines.append(f"{k}\t8\t{p}")
    if len(sel)!=12 or len(views)!=48:raise ValueError("shape")
    local.mkdir(parents=True,exist_ok=True)
    (local/"input.tsv").write_text("\n".join(lines)+"\n")
    write(local/"views.json",views)
    return sel,views
def parse(raw,views):
    lines=raw.splitlines()
    load=lines[0].split("\t")
    if len(load)!=3 or load[0]!="LOAD" or not all(math.isfinite(float(z)) and float(z)>=0 for z in load[1:]):raise ValueError("load")
    pred={}
    for line in lines[1:]:
        k,n,h,label,c,w,*z=line.split("\t")
        if k in pred or k not in views or not 0<int(n)<=1024 or len(label)!=1 or label not in "ABCDEFGH" or not bytes.fromhex(h) or len(z)!=9:raise ValueError("row")
        nums=list(map(float,[c,w]+z))
        if not all(map(math.isfinite,nums)) or min(nums[:2])<0 or float(z[ord(label)-65])!=max(map(float,z[:8])):raise ValueError("logits")
        pred[k]=views[k]["order"][ord(label)-65]
    if set(pred)!=set(views):raise ValueError("coverage")
    return pred
def merge(pred,sel):
    out={}
    for m in sel:
        i=m["id"];out[i]={}
        for c in ("both","none"):
            x,y=(pred[f"{i}-{c}-{j}"] for j in (0,1))
            out[i][c]=x if x==y else None
    return out
def execute(qroot,sroot,workspace,local,run):
    t,c=time.monotonic(),time.process_time()
    sel,views=prepare(qroot,sroot,local)
    prep={"wall_s":time.monotonic()-t,"cpu_s":time.process_time()-c}
    family,name,revision,weight,_=STATES["dory1"];rt=workspace/family/"llama.cpp";model=workspace/family/name
    if sha(model)!=weight or subprocess.check_output(["git","-C",str(rt),"rev-parse","HEAD"],text=True).strip()!=revision:raise ValueError("model/runtime")
    exe=local/"probe";lib=rt/"build/bin"
    subprocess.run(["g++","-O2","-std=c++17","-I",str(rt/"include"),"-I",str(rt/"ggml/include"),str(ROOT/"tools/x674_qasc_probe.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),"-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True,timeout=60)
    link=dict(prep=prep,setup_verify_link_wall_s=time.monotonic()-t,model_sha256=weight,runtime_rev=revision,probe_sha256=sha(exe),input_sha256=sha(local/"input.tsv"),views_sha256=sha(local/"views.json"))
    write(run/"link.json",link)
    for depth in (1,2):
        raw=run/f"raw-{depth}.tsv";t,c=time.monotonic(),time.process_time();b=resource.getrusage(resource.RUSAGE_CHILDREN)
        with (local/"input.tsv").open() as stdin, raw.open("w") as stdout,(local/f"log-{depth}").open("w") as stderr:
            try:rc=subprocess.run([str(exe),str(model),str(depth),"48"],stdin=stdin,stdout=stdout,stderr=stderr,timeout=600,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CPU,(3600,3600)),env={"PATH":"/usr/bin:/bin:/usr/local/bin","HOME":"/tmp","TMPDIR":"/tmp","LANG":"C.UTF-8"}).returncode
            except subprocess.TimeoutExpired:rc=124
        r=resource.getrusage(resource.RUSAGE_CHILDREN)
        receipt=dict(depth=depth,exit_code=rc,raw_sha256=sha(raw),actual=max(0,len(raw.read_text().splitlines())-1),child_cpu_s=r.ru_utime+r.ru_stime-b.ru_utime-b.ru_stime,wall_s=time.monotonic()-t,peak_children_rss_kib=r.ru_maxrss,parent_cpu_s=time.process_time()-c,**link)
        try:
            if rc:raise ValueError("nonzero exit")
            out=merge(parse(raw.read_text(),views),sel)
            path=run/f"choices-{depth}.json";write(path,out);receipt["choices_sha256"]=sha(path)
        except (ValueError,IndexError,KeyError) as e:receipt["error"]=str(e)
        write(run/f"process-{depth}.json",receipt)
        if "error" in receipt:raise SystemExit(1)
def grade(qroot,sroot,local,run):
    import pyarrow.parquet as pq
    sel,views=prepare(qroot,sroot,local)
    link=json.loads((run/"link.json").read_text())
    if link["input_sha256"]!=sha(local/"input.tsv") or link["views_sha256"]!=sha(local/"views.json"):raise ValueError("input receipts")
    arms={};metrics={}
    for d in (1,2):
        raw=run/f"raw-{d}.tsv";r=json.loads((run/f"process-{d}.json").read_text());p=run/f"choices-{d}.json"
        if r["depth"]!=d or r["exit_code"] or r["actual"]!=48 or r["raw_sha256"]!=sha(raw) or r["choices_sha256"]!=sha(p) or any(r[k]!=v for k,v in link.items()):raise ValueError("run receipts")
        arms[d]=merge(parse(raw.read_text(),views),sel)
        if arms[d]!=json.loads(p.read_text()):raise ValueError("choice receipt")
        metrics[d]=r
    ids=[m["id"] for m in sel]
    data=pq.read_table(qroot/"validation.parquet",columns=["id","answerKey","choices"],filters=[("id","in",ids)]).to_pylist()
    if len(data)!=12 or {r["id"] for r in data}!=set(ids):raise ValueError("grade cohort")
    targets={r["id"]:sorted(r["choices"]["text"],key=lambda x:(q.norm(x),x)).index(dict(zip(r["choices"]["label"],r["choices"]["text"]))[r["answerKey"]]) for r in data}
    rows=[dict(id=m["id"],target=targets[m["id"]],hold_all=None,literal=m["literal"],**{f"{c}{d}":arms[d][m["id"]][c] for c in ("both","none") for d in (1,2)}) for m in sel]
    counts={}
    for k in ("hold_all","literal","both1","none1","both2","none2"):
        c=sum(r[k]==r["target"] for r in rows);h=sum(r[k] is None for r in rows);w=sum(r[k] is not None and r[k]!=r["target"] for r in rows)
        if c+h+w!=12:raise ValueError("recount")
        counts[k]=dict(correct=c,wrong=w,hold=h)
    effects={}
    for d in (1,2):
        b,n=f"both{d}",f"none{d}"
        gains=sum(r[b]==r["target"] and r[n]!=r["target"] for r in rows);lost=sum(r[n]==r["target"] and r[b]!=r["target"] for r in rows);added=sum(r[b] is not None and r[b]!=r["target"] and (r[n] is None or r[n]==r["target"]) for r in rows)
        effects[d]=dict(gains=gains,lost=lost,added_wrong=added,qualify=counts[b]["correct"]>=10 and counts[b]["wrong"]==0 and gains-lost>=2 and lost==0 and added==0,cpu_per_correct=(metrics[d]["child_cpu_s"]+metrics[d]["parent_cpu_s"]+link["prep"]["cpu_s"])/max(1,counts[b]["correct"]))
    prefer2=effects[2]["qualify"] and counts["both2"]["correct"]>counts["both1"]["correct"] and counts["both2"]["wrong"]<=counts["both1"]["wrong"] and effects[2]["cpu_per_correct"]<=effects[1]["cpu_per_correct"]
    write(run/"score.json",dict(rows=rows,counts=counts,effects=effects,prefer2=prefer2,qualification=any(x["qualify"] for x in effects.values())))
if __name__=="__main__":
    stage,*args=sys.argv[1:]
    if stage=="execute":execute(*map(Path,args))
    elif stage=="grade":grade(*map(Path,args))
    else:raise ValueError("stage")
