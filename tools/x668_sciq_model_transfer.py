"""Actual direct and routed Dory proposals on the immutable X667 reserve."""
import argparse
import json
import resource
import subprocess
import tempfile
import time
from pathlib import Path
from tools import x664_sciq as b
from tools import x667_sciq_transfer as transfer

ROOT=Path(__file__).resolve().parents[1]
FROZEN=ROOT/"runs/X667-dev-001/manifest.json"
SHA="19e3d2d51838fc340d940fa13a09ab0d80f558cb9466e1aeb006aed2443e6750"
ARMS=("direct","routed")

def prepare(source,out,arm):
    if arm not in ARMS or b.digest(FROZEN)!=SHA:raise ValueError("bad arm or source manifest")
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/"manifest.json";transfer.prepare(source,f)
        if f.read_bytes()!=FROZEN.read_bytes():raise ValueError("frozen replay mismatch")
    rows=b.read_rows(source); manifest=json.loads(FROZEN.read_text())["rows"]
    selected=[m for m in manifest if m["cohort"]=="assessment"]
    if len(selected)!=48 or sum(len(m["literal"])==1 for m in selected)!=42:raise ValueError("cohort shape")
    views=[];lines=[]
    for m in selected:
        q,s,opts=b.fields(rows[m["row"]])
        for rev,order in enumerate(([0,1,2,3],[3,2,1,0])):
            p=b.prompt(q,s,opts,order).replace("\n"," | ")
            if b.sha(p.encode())!=m["prompt_sha256"][rev]:raise ValueError("prompt identity")
            pid=f'{m["row"]}-{rev}'
            if arm=="direct" or len(m["literal"])!=1:
                views.append(dict(id=pid,row=m["row"],order=order,literal=m["literal"]))
                lines.append(f"{pid}\t4\t{p}")
    if len(views)!=(96 if arm=="direct" else 12):raise ValueError("view count")
    (out/"selected.tsv").write_text("\n".join(lines)+"\n")
    b.write(out/"views.json",views)
    return views,selected

def merged(selected,views,pred,arm):
    if arm not in ARMS or len(pred)!=(96 if arm=="direct" else 12) or {m["id"] for m in views}!=set(pred):raise ValueError("prediction coverage")
    choices={}
    for m in selected:
        i=m["row"]
        if arm=="routed" and len(m["literal"])==1:c=m["literal"][0]
        else:
            a,z=[pred[f"{i}-{j}"]["option"] for j in (0,1)]
            c=a if a==z else None
        choices[str(i)]=c
    return choices

def setup(workspace,local,run):
    family,name,revision,weight,_=b.STATES["dory1"]
    rt=workspace/family/"llama.cpp";model=workspace/family/name
    c,t=time.process_time(),time.monotonic()
    if b.digest(model)!=weight or subprocess.check_output(["git","-C",str(rt),"rev-parse","HEAD"],text=True).strip()!=revision:
        raise ValueError("model/runtime identity")
    verify=dict(cpu_s=time.process_time()-c,wall_s=time.monotonic()-t)
    exe=local/"probe";lib=rt/"build/bin"
    c,t=time.process_time(),time.monotonic()
    before=resource.getrusage(resource.RUSAGE_CHILDREN)
    subprocess.run(["g++","-O2","-std=c++17","-I",str(rt/"include"),"-I",str(rt/"ggml/include"),
                    str(ROOT/"tools/x668_batch_probe.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),
                    "-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True,timeout=60)
    after=resource.getrusage(resource.RUSAGE_CHILDREN)
    link=dict(wall_s=time.monotonic()-t,cpu_s=time.process_time()-c+after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)
    b.write(run/"link.json",dict(weight_sha256=weight,runtime_rev=revision,probe_sha256=b.digest(exe),verify=verify,link=link))



def execute(source,workspace,local,run,arm):
    c,t=time.process_time(),time.monotonic()
    out=local/arm;out.mkdir()
    views,selected=prepare(source,out,arm)
    prep=dict(cpu_s=time.process_time()-c,wall_s=time.monotonic()-t)
    family,name,revision,weight,_=b.STATES["dory1"];model=workspace/family/name
    link=json.loads((run/"link.json").read_text());exe=local/"probe"
    if b.digest(exe)!=link["probe_sha256"]:raise ValueError("probe identity")
    raw=run/f"raw-{arm}.tsv";before=resource.getrusage(resource.RUSAGE_CHILDREN);s=time.monotonic()
    with (out/"selected.tsv").open() as stdin,raw.open("w") as stdout,(out/"model.log").open("w") as stderr:
        try:
            rc=subprocess.run([str(exe),str(model),"1",str(len(views))],stdin=stdin,stdout=stdout,stderr=stderr,timeout=600,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CPU,(3600,3600)),env={"PATH":"/usr/bin:/bin:/usr/local/bin","HOME":"/tmp","TMPDIR":"/tmp","LANG":"C.UTF-8"}).returncode
        except subprocess.TimeoutExpired:rc=124
    after=resource.getrusage(resource.RUSAGE_CHILDREN);child=after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime;cw=time.monotonic()-s
    receipt=dict(arm=arm,exit_code=rc,expected=len(views),prepare=prep,child_cpu_s=child,child_wall_s=cw,peak_child_rss_kib=after.ru_maxrss,raw_sha256=b.digest(raw),input_sha256=b.digest(out/"selected.tsv"),views_sha256=b.digest(out/"views.json"),model_sha256=weight,runtime_rev=revision,probe_sha256=link["probe_sha256"])
    try:
        pred,load=b.parse(raw.read_text(),{m["id"]:m for m in views})
        receipt["actual"]=len(pred);receipt["load"]=load
        if rc or load is None:raise ValueError("incomplete")
        choices=merged(selected,views,pred,arm)
        b.write(run/f"choices-{arm}.json",choices)
        receipt["choices_sha256"]=b.digest(run/f"choices-{arm}.json")
    except (ValueError,KeyError) as e:receipt["error"]=str(e)
    receipt.update(parent_cpu_s=time.process_time()-c,total_wall_s=time.monotonic()-t);receipt["total_cpu_s"]=receipt["parent_cpu_s"]+child
    b.write(run/f"process-{arm}.json",receipt)
    if rc or "error" in receipt:raise SystemExit(1)

def grade(source,run):
    rows=b.read_rows(source);p={};choices={};receipts={}
    for arm in ARMS:
        with tempfile.TemporaryDirectory() as tmp:
            v,selected=prepare(source,Path(tmp),arm)
            r=json.loads((run/f"process-{arm}.json").read_text());receipts[arm]=r
            raw=run/f"raw-{arm}.tsv"
            if r["exit_code"] or r["raw_sha256"]!=b.digest(raw) or r["input_sha256"]!=b.digest(Path(tmp)/"selected.tsv") or r["views_sha256"]!=b.digest(Path(tmp)/"views.json") or r["model_sha256"]!=b.STATES["dory1"][3] or r["runtime_rev"]!=b.STATES["dory1"][2]:raise ValueError("receipt")
            p[arm],load=b.parse(raw.read_text(),{m["id"]:m for m in v})
            choices[arm]=merged(selected,v,p[arm],arm)
            f=run/f"choices-{arm}.json"
            if r["choices_sha256"]!=b.digest(f) or choices[arm]!=json.loads(f.read_text()):raise ValueError("choice receipt")
    same=sum(p["direct"][k]["option"]==v["option"] for k,v in p["routed"].items())
    names=("hold_all","literal","direct","routed","agreement")
    counts={a:dict(correct=0,wrong=0,hold=0) for a in names}
    strata=dict(literal_wrong_resolved=0,literal_correct_damaged=0,shared_wrong=0,literal_wrong_model_hold=0)
    outcomes=[]
    for m in selected:
        i=str(m["row"]);opts=b.fields(rows[int(i)])[2];target=opts.index(rows[int(i)]["correct_answer"])
        lit=m["literal"][0] if len(m["literal"])==1 else None
        direct=choices["direct"][i];routed=choices["routed"][i]
        vals=(None,lit,direct,routed,direct if lit is None or direct==lit else None)
        row=dict(row=int(i),target_index=target,choices=dict(zip(names,vals)))
        for a,val in zip(names,vals):
            label="hold" if val is None else "correct" if val==target else "wrong";counts[a][label]+=1
        if lit is not None:
            if lit!=target:
                if direct==target:strata["literal_wrong_resolved"]+=1
                elif direct is None:strata["literal_wrong_model_hold"]+=1
                elif direct==lit:strata["shared_wrong"]+=1
            elif direct is not None and direct!=target:strata["literal_correct_damaged"]+=1
        outcomes.append(row)
    # Separate recount directly from frozen choice rows, no scoring helper.
    for a in names:
        vals=[x["choices"][a] for x in outcomes]
        same_count=sum(x==y["target_index"] for x,y in zip(vals,outcomes))
        hold=vals.count(None)
        if counts[a]!=dict(correct=same_count,hold=hold,wrong=48-same_count-hold):raise ValueError("recount mismatch")
    cpu=1-receipts["routed"]["total_cpu_s"]/receipts["direct"]["total_cpu_s"]
    qualify=same==12 and cpu>=.25 and counts["routed"]["correct"]>=counts["direct"]["correct"] and counts["routed"]["wrong"]<=counts["direct"]["wrong"]
    b.write(run/"score.json",dict(counts=counts,strata=strata,overlap=same,cpu_reduction=cpu,qualification=qualify,outcomes=outcomes))
def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("setup","direct","routed","score"));p.add_argument("source",type=Path);p.add_argument("workspace",type=Path);p.add_argument("local",type=Path);p.add_argument("run",type=Path);a=p.parse_args()
    if a.stage=="setup":setup(a.workspace,a.local,a.run)
    elif a.stage=="score":grade(a.source,a.run)
    else:execute(a.source,a.workspace,a.local,a.run,a.stage)
if __name__=="__main__":main()
