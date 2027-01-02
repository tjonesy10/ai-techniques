"""Measured fixed-panel direct versus literal-first Dory requests."""
import argparse
import json
import resource
import subprocess
import time
from pathlib import Path
from tools import x664_sciq as base

ROOT=Path(__file__).resolve().parents[1]
PREV=ROOT/"runs/X664-dev-001"
SCHEDULE=("direct","routed","routed","direct")


def prepare_arm(source,local,arm):
    base.prepare(source,local)
    manifest=(local/"manifest.json").read_bytes()
    if manifest!=(PREV/"manifest.json").read_bytes():
        raise ValueError("frozen manifest mismatch")
    expected=(PREV/"input-sha256.txt").read_text().split()[0]
    if base.digest(local/"inputs.tsv")!=expected:
        raise ValueError("frozen input mismatch")
    ms=json.loads(manifest)
    lines=(local/"inputs.tsv").read_text().splitlines()
    chosen=select_views(ms,lines,arm)
    (local/"selected.tsv").write_text("\n".join(chosen)+"\n")
    return ms


def select_views(ms,lines,arm):
    if arm not in SCHEDULE or len(ms)!=24 or len(lines)!=24:
        raise ValueError("invalid arm or batch count")
    seen=set();chosen=[]
    for a,b in zip(ms[::2],ms[1::2]):
        if (a["row"] in seen or a["row"]!=b["row"] or a["literal"]!=b["literal"]
                or a["order"]!=[0,1,2,3] or b["order"]!=[3,2,1,0]):
            raise ValueError("malformed paired views")
        seen.add(a["row"])
    for m,line in zip(ms,lines):
        if line.split("\t",1)[0]!=m["id"]:
            raise ValueError("input/manifest identity")
        if arm=="direct" or len(m["literal"])!=1:
            chosen.append(line)
    if len(chosen)!=(24 if arm=="direct" else 12):
        raise ValueError("routing count")
    return chosen


def merge(ms,pred,arm):
    wanted={m["id"] for m in ms if arm=="direct" or len(m["literal"])!=1}
    if set(pred)!=wanted:
        raise ValueError("prediction coverage")
    result={}
    for a,b in zip(ms[::2],ms[1::2]):
        if arm=="routed" and len(a["literal"])==1:
            c=a["literal"][0]
        else:
            x,y=pred[a["id"]]["option"],pred[b["id"]]["option"]
            c=x if x==y else None
        result[str(a["row"])]=c
    return result


def setup(workspace,local,run):
    family,name,revision,weight,_=base.STATES["dory1"]
    rt=workspace/family/"llama.cpp";model=workspace/family/name
    c,t=time.process_time(),time.monotonic()
    if base.digest(model)!=weight or subprocess.check_output(["git","-C",str(rt),"rev-parse","HEAD"],text=True).strip()!=revision:
        raise ValueError("model/runtime identity")
    verify=dict(cpu_s=time.process_time()-c,wall_s=time.monotonic()-t)
    exe=local/"probe";lib=rt/"build/bin"
    c,t=time.process_time(),time.monotonic()
    before=resource.getrusage(resource.RUSAGE_CHILDREN)
    subprocess.run(["g++","-O2","-std=c++17","-I",str(rt/"include"),"-I",str(rt/"ggml/include"),
                    str(ROOT/"tools/x666_batch_probe.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),
                    "-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True,timeout=60)
    after=resource.getrusage(resource.RUSAGE_CHILDREN)
    link=dict(wall_s=time.monotonic()-t,cpu_s=time.process_time()-c+after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)
    base.write(run/"link.json",dict(weight_sha256=weight,runtime_rev=revision,probe_sha256=base.digest(exe),verify=verify,link=link))


def execute(source,workspace,local,run,index):
    arm=SCHEDULE[index];n=24 if arm=="direct" else 12
    c,t=time.process_time(),time.monotonic()
    work=local/f"arm-{index}";work.mkdir(exist_ok=False)
    ms=prepare_arm(source,work,arm)
    prepare=dict(cpu_s=time.process_time()-c,wall_s=time.monotonic()-t)
    family,name,revision,weight,_=base.STATES["dory1"]
    exe=local/"probe";model=workspace/family/name
    link=json.loads((run/"link.json").read_text())
    if base.digest(exe)!=link["probe_sha256"]:
        raise ValueError("probe identity")
    raw=run/f"raw-{index}.tsv";b=resource.getrusage(resource.RUSAGE_CHILDREN);m=time.monotonic()
    with (work/"selected.tsv").open() as stdin,raw.open("w") as stdout,(work/"model.log").open("w") as stderr:
        try:
            rc=subprocess.run([str(exe),str(model),"1",str(n)],stdin=stdin,stdout=stdout,stderr=stderr,
                timeout=300,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CPU,(1800,1800)),
                env={"PATH":"/usr/bin:/bin:/usr/local/bin","HOME":"/tmp","TMPDIR":"/tmp","LANG":"C.UTF-8"}).returncode
        except subprocess.TimeoutExpired:rc=124
    a=resource.getrusage(resource.RUSAGE_CHILDREN)
    child=a.ru_utime+a.ru_stime-b.ru_utime-b.ru_stime
    model_wall=time.monotonic()-m
    receipt=dict(index=index,arm=arm,expected_forwards=n,exit_code=rc,prepare=prepare,
        child_cpu_s=child,child_wall_s=model_wall,peak_child_rss_kib=a.ru_maxrss,raw_sha256=base.digest(raw),
        input_sha256=base.digest(work/"selected.tsv"),manifest_sha256=base.digest(work/"manifest.json"),
        weight_sha256=weight,runtime_rev=revision,probe_sha256=link["probe_sha256"])
    try:
        pred,load=base.parse(raw.read_text(),{m["id"]:m for m in ms})
        receipt["actual_forwards"]=len(pred);receipt["load"]=load
        if rc or load is None:raise ValueError("incomplete execution")
        choices=merge(ms,pred,arm)
        base.write(run/f"choices-{index}.json",choices)
        receipt["choice_sha256"]=base.digest(run/f"choices-{index}.json")
    except ValueError as e:
        receipt["error"]=str(e)
    receipt.update(parent_cpu_s=time.process_time()-c,total_wall_s=time.monotonic()-t)
    receipt["total_cpu_s"]=receipt["parent_cpu_s"]+child
    base.write(run/f"process-{index}.json",receipt)
    if rc or "error" in receipt:raise SystemExit(1)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=("setup","execute"));p.add_argument("source",type=Path);p.add_argument("workspace",type=Path)
    p.add_argument("local",type=Path);p.add_argument("run",type=Path);p.add_argument("index",type=int,nargs="?")
    a=p.parse_args()
    if a.stage=="setup":setup(a.workspace,a.local,a.run)
    else:execute(a.source,a.workspace,a.local,a.run,a.index)

if __name__=="__main__":main()
