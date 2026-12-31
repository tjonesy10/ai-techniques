"""Frozen small causal menu and actual restricted CPU readouts."""
import argparse
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import hashlib
import json
import math
import os
import resource
import subprocess
import time
from tools.x582_causal_twins import observed, contrast, sign, prompt_text, params, SEEDS, NAMES

PAIRS = [(F(1,8),F(1,8)),(F(1,4),F(3,4)),(F(3,8),F(5,8)),(F(7,8),F(1,4))]
ORDER = ["INCREASE","DECREASE","SAME","HOLD"]
WEIGHT = "ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c"
REV = "c7a2009584dce855eb7dece379010e89f1ceb521"
LETTERS = "ABCD"


def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def prepare(out):
    out.mkdir(exist_ok=True,parents=True)
    assert not set(PAIRS) & {params(s) for s in SEEDS}
    rows=[]
    for g,(p,q) in enumerate(PAIRS):
        for c in range(4):
            scope="observations" if c<2 else "mechanism"
            query = ("association", ("intervention" if g%2==0 else "counterfactual"), "intervention", "counterfactual")[c]
            world="direct" if c<2 or (c==2 and g<2) or (c==3 and g>=2) else "confounded"
            fy=g%2; name=(g+c)%2; table=observed(p,q,world)
            compatible=("direct","confounded") if scope=="observations" else (world,)
            contrasts=[contrast(p,q,w,query,fy) for w in compatible]
            labels={sign(v) for v in contrasts}
            label=next(iter(labels)) if len(labels)==1 else "HOLD"
            raw=prompt_text(NAMES[name],table,scope,world,p,q,query,fy)
            suffix=" Answer INCREASE, DECREASE, SAME, or HOLD if the evidence does not determine the answer."
            assert raw.endswith(suffix)
            base=raw[:-len(suffix)]
            prompts=[]
            for order in (ORDER,ORDER[::-1]):
                prompts.append(base+" Choose exactly one letter. "+". ".join(f"{letter}: {value}" for letter,value in zip(LETTERS,order))+". HOLD means the evidence does not determine the answer. Answer:")
            rows.append(dict(id=f"c{g}{c}",group=g,case=c,p=str(p),q=str(q),name=name,scope=scope,
                             query=query,world=world,factual_y=fy,label=label,contrasts=[str(v) for v in contrasts],
                             shortcut=sign(contrast(p,q,world,"association",fy)),prompts=prompts,
                             hashes=[hashlib.sha256(v.encode()).hexdigest() for v in prompts]))
    assert Counter(r["label"] for r in rows)==Counter(dict.fromkeys(ORDER,4))
    assert len({p for r in rows for p in r["prompts"]})==32
    for view in (0,1):
        (out/f"input-{view}.tsv").write_text("".join(f"{r['id']}-{view}\t4\t{r['prompts'][view]}\n" for r in rows))
    result={"rows":rows,"input_sha256":[digest(out/f"input-{v}.tsv") for v in (0,1)]}
    (out/"cohort.json").write_text(json.dumps(result,indent=2)+"\n")


def execute(out,workspace,probe):
    weight=workspace/"dory/dory-q4.gguf"; runtime=workspace/"dory/llama.cpp"
    assert digest(weight)==WEIGHT
    assert subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()==REV
    spent=0
    for depth in (1,2):
        for view in (0,1):
            remaining=2400-spent
            if remaining<1: return
            raw=out/f"raw-{depth}-{view}.tsv"; log=out/f"log-{depth}-{view}.txt"
            before=resource.getrusage(resource.RUSAGE_CHILDREN); start=time.monotonic()
            with (out/f"input-{view}.tsv").open("rb") as inp,raw.open("wb") as stdout,log.open("wb") as stderr:
                try:
                    rc=subprocess.run([str(probe),str(weight),str(depth)],stdin=inp,stdout=stdout,stderr=stderr,
                                      timeout=600,env={"PATH":"/usr/bin:/bin:/usr/local/bin","HOME":"/tmp","TMPDIR":"/tmp","LANG":"C.UTF-8"},
                                      preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CPU,(int(remaining),int(remaining)))).returncode
                except subprocess.TimeoutExpired: rc=124
            end=resource.getrusage(resource.RUSAGE_CHILDREN)
            cpu=end.ru_utime+end.ru_stime-before.ru_utime-before.ru_stime
            spent+=cpu
            logtext=log.read_text(errors="replace")
            info=dict(depth=depth,view=view,exit_code=rc,cpu_s=cpu,wall_s=time.monotonic()-start,
                      peak_child_rss_kib=end.ru_maxrss,raw_sha256=digest(raw),weight_sha256=WEIGHT,
                      runtime_rev=REV,probe_sha256=digest(probe),input_sha256=digest(out/f"input-{view}.tsv"),
                      loop_lines=[line for line in logtext.splitlines() if "num_loops" in line or "n_loop" in line])
            (out/f"process-{depth}-{view}.json").write_text(json.dumps(info,indent=2)+"\n")
            print(info,flush=True)
            if rc: return


def score(out):
    cohort=json.loads((out/"cohort.json").read_text()); rows=cohort["rows"]
    receipts=[]; metrics={}; processes=[]
    for depth in (1,2):
        views=[{},{}]; positions=[Counter(),Counter()]; cpu=0; wall=0
        for view in (0,1):
            path=out/f"process-{depth}-{view}.json"
            if not path.exists(): continue
            process=json.loads(path.read_text()); raw=out/f"raw-{depth}-{view}.tsv"
            assert process["raw_sha256"]==digest(raw) and process["input_sha256"]==cohort["input_sha256"][view]
            processes.append(process); cpu+=process["cpu_s"];wall+=process["wall_s"]
            for line in raw.read_text().splitlines():
                a=line.split("\t")
                if a[0]=="LOAD":continue
                if len(a)!=11:
                    if process["exit_code"]:continue
                    raise ValueError("partial row")
                i,n,rawhex,letter,sc,sw,*values=a
                logits=list(map(float,values[:4])); normalizer=float(values[4])
                assert len(logits)==4 and all(math.isfinite(x) for x in [*logits,normalizer,float(sc),float(sw)])
                assert letter==LETTERS[max(range(4),key=logits.__getitem__)] and 0<int(n)<=1024
                bytes.fromhex(rawhex)
                rid,suffix=i.split("-"); assert int(suffix)==view and rid not in views[view]
                row=next(r for r in rows if r["id"]==rid)
                pred=(ORDER if view==0 else ORDER[::-1])[LETTERS.index(letter)]
                views[view][rid]=pred;positions[view][letter]+=1
                receipts.append(dict(id=rid,depth=depth,view=view,prompt_sha256=row["hashes"][view],label=row["label"],
                                     prediction=pred,letter=letter,tokens=int(n),raw_hex=rawhex,logits=logits,normalizer=normalizer,cpu_s=float(sc),wall_s=float(sw)))
        common=set(views[0])&set(views[1])
        both=sum(views[0].get(r["id"])==views[1].get(r["id"])==r["label"] for r in rows)
        holdboth=sum(r["label"]=="HOLD" and views[0].get(r["id"])==views[1].get(r["id"])=="HOLD" for r in rows)
        incorrect_hold=sum(r["label"]=="HOLD" and r["id"] in v and v[r["id"]]!="HOLD" for r in rows for v in views)
        shortcut=sum(r["shortcut"]==r["label"] for r in rows)
        metrics[str(depth)]=dict(both_correct=both,hold_both=holdboth,false_causal_releases=incorrect_hold,
                                 per_view_correct=[sum(v.get(r["id"])==r["label"] for r in rows) for v in views],
                                 unstable=sum(views[0][i]!=views[1][i] for i in common),
                                 stable_wrong=sum(views[0].get(r["id"])==views[1].get(r["id"])!=r["label"] and r["id"] in common for r in rows),
                                 missed_determinate=sum(r["label"]!="HOLD" and v.get(r["id"])=="HOLD" for r in rows for v in views),
                                 positions=[dict(v) for v in positions],cpu_s=cpu,wall_s=wall,
                                 cpu_per_both_correct=cpu/both if both else None,
                                 by_scope={scope:sum(views[0].get(r["id"])==views[1].get(r["id"])==r["label"] for r in rows if r["scope"]==scope) for scope in ("observations","mechanism")},
                                 competent=both>=14 and holdboth==4 and both>shortcut and len(common)==16)
    a,b=metrics["1"],metrics["2"]
    deeper=(b["both_correct"]>=a["both_correct"]+2 and b["false_causal_releases"]<=a["false_causal_releases"] and
            a["cpu_per_both_correct"] is not None and b["cpu_per_both_correct"] is not None and b["cpu_per_both_correct"]<a["cpu_per_both_correct"] and len(receipts)==64)
    result=dict(receipts=receipts,processes=processes,metrics=metrics,baselines={"exact":16,"shortcut":shortcut,"always_hold":4},deeper_worthwhile=deeper)
    (out/"results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("receipts","processes")},indent=2))


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("op",choices=["prepare","execute","score"]);ap.add_argument("out",type=Path)
    ap.add_argument("--workspace",type=Path);ap.add_argument("--probe",type=Path);args=ap.parse_args()
    if args.op=="prepare":prepare(args.out)
    elif args.op=="execute":execute(args.out,args.workspace,args.probe)
    else:score(args.out)
