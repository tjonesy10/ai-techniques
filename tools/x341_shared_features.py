"""Exact feature-matrix reuse across candidate text classifiers; fresh X339 source blocks."""
from __future__ import annotations
import argparse, collections, hashlib, json, statistics, time
from pathlib import Path
from tools.x339_real_pipeline_transfer import CANDIDATES, classifier, fixture as previous, h, norm, read, manifest
SALT = "x341-shared-features-v1:"
ARMS = ("reset_separate", "reset_shared", "screen_separate", "screen_shared")
REPEATS = 5
SPLITS = ("train", "dev", "witness", "hidden")
ROOT=Path(__file__).resolve().parents[1]

def fixture(src):
    used={norm(r["text"]) for t in previous(src) for s in SPLITS for r in t[s]}
    data=read(src)
    counts=collections.Counter(norm(x) for ds in data.values() for rs in ds.values() for x,y in rs)
    families={}
    for source,ds in data.items():
        by={}
        for split,rs in ds.items():
            g=collections.defaultdict(list)
            for i,(x,y) in enumerate(rs):
                if counts[norm(x)]==1 and norm(x) not in used:
                    g[y].append(dict(text=x,label=y,idx=i,source_sha256=h(x)))
            by[split]=g
        eligible=[y for y,rs in by["train"].items() if len(rs)>=16 and len(by["test"][y])>=16]
        eligible.sort(key=lambda y:h(SALT+source+y));assert len(eligible)>=64
        groups=[]
        for g in range(8):
            labels=eligible[8*g:8*g+8];train=[];dev=[];witness=[];hidden=[]
            for y in labels:
                t=sorted(by["train"][y],key=lambda r:h(SALT+source+"train"+str(r["idx"])))[:16]
                e=sorted(by["test"][y],key=lambda r:h(SALT+source+"test"+str(r["idx"])))[:16]
                train+=t[:12];dev+=t[12:];witness+=e[:4];hidden+=e[4:]
            groups.append(dict(uid=f"{source}-{g}",source=source,labels=labels,train=train,dev=dev,witness=witness,hidden=hidden))
        families[source]=groups
    seq=[]
    for i in range(0,8,2):seq+=families["banking"][i:i+2]+families["clinc"][i:i+2]
    selected=[norm(r["text"]) for t in seq for s in SPLITS for r in t[s]]
    assert len(selected)==len(set(selected))==4096 and not used.intersection(selected)
    return seq

def texts(rows):return [r["text"] for r in rows]
def labels(rows):return [r["label"] for r in rows]
def score(clf,X,rows):return sum(a==b for a,b in zip(clf.predict(X),labels(rows)))

class Phase:
    """A unique train/evaluation split per task. Only identical feature families share."""
    def __init__(self,train,valid,shared):
        self.train,self.valid,self.shared=train,valid,shared
        self.cache={};self.vector_fits=0;self.classifier_fits=0;self.nnz=0
    def fit(self,c):
        family,_=c
        pipe=classifier(c)
        vec,clf=(x[1] for x in pipe.steps)
        if self.shared and family in self.cache:
            vec,X,V=self.cache[family]
        else:
            X=vec.fit_transform(texts(self.train));V=vec.transform(texts(self.valid))
            self.vector_fits+=1;self.nnz+=X.nnz+V.nnz
            if self.shared:self.cache[family]=(vec,X,V)
        clf.fit(X,labels(self.train));self.classifier_fits+=1
        return c,score(clf,V,self.valid),vec,clf

def evaluate_one(t,i,arm):
    start=time.process_time()
    shared=arm.endswith("_shared");screen=arm.startswith("screen")
    ordered=sorted(CANDIDATES,key=lambda c:h(SALT+t["uid"]+str(c)));rank=[];sf=sv=sn=0
    if i==0:choose=ordered
    elif not screen:choose=ordered[:4]
    else:
        train=[];valid=[]
        for k in range(8):
            train+=t["train"][12*k:12*k+3];valid+=t["train"][12*k+3:12*k+4]
        p=Phase(train,valid,shared)
        rank=[(c,n) for c,n,_,_ in (p.fit(c) for c in CANDIDATES)]
        choose=[c for c,_ in sorted(rank,key=lambda x:(-x[1],x[0]))[:2]]
        sf,sv,sn=p.classifier_fits,p.vector_fits,p.nnz
        del p
    p=Phase(t["train"],t["dev"],shared);fs=[p.fit(c) for c in choose]
    c,dev,vec,clf=min(fs,key=lambda x:(-x[1],x[0]))
    proposed=dev>=21  # 65% of 32
    w=score(clf,vec.transform(texts(t["witness"])),t["witness"]) if proposed else None
    released=proposed and w>=21
    dt=time.process_time()-start
    # Hidden scoring excluded from decision timing; never feeds selection.
    start=time.process_time()
    predictions=clf.predict(vec.transform(texts(t["hidden"]))).tolist()
    held=sum(a==b for a,b in zip(predictions,labels(t["hidden"])))
    hidden_cpu=time.process_time()-start
    row=dict(task=t["uid"],step=i,arm=arm,selected=list(c),screen_rank=[[list(k),v] for k,v in rank],
        full_scores=[[list(k),v] for k,v,_,_ in fs],dev_correct=dev,witness_correct=w,
        hidden_correct=held,hidden_predictions_sha256=h(json.dumps(predictions,separators=(",",":"))),
        good_release=released and held>=63,false_release=released and held<63,
        classifier_fits=sf+p.classifier_fits,vector_fits=sv+p.vector_fits,feature_nnz_constructed=sn+p.nnz,
        witness_rows=32*int(proposed))
    return row,dt,hidden_cpu

def evaluate(tasks,repeats=REPEATS):
    reference=None;timings=[]
    for repeat in range(repeats):
        rows=[];costs={a:dict(warmup=0.,transfer=0.,hidden=0.) for a in ARMS}
        for i,t in enumerate(tasks):
            # Rotate arms across tasks and repeats to reduce order bias.
            shift=(repeat+i)%len(ARMS)
            for a in ARMS[shift:]+ARMS[:shift]:
                row,dt,hidden_cpu=evaluate_one(t,i,a);rows.append(row)
                costs[a]["warmup" if i==0 else "transfer"]+=dt;costs[a]["hidden"]+=hidden_cpu
        rows.sort(key=lambda r:(r["step"],r["arm"]))
        if reference is None:reference=rows
        else:assert rows==reference
        timings.append(costs)
    return reference,timings

def summarize(rows,timings):
    from sklearn import __version__ as sklearn_version
    measures=("hidden_correct","good_release","false_release","classifier_fits","vector_fits","feature_nnz_constructed","witness_rows")
    arms={}
    for a in ARMS:
        rr=[r for r in rows if r["arm"]==a and r["step"]>0]
        arms[a]={k:sum(r[k] for r in rr) for k in measures}
        arms[a]["transfer_cpu_s_median"]=statistics.median(t[a]["transfer"] for t in timings)
        arms[a]["warmup_cpu_s_median"]=statistics.median(t[a]["warmup"] for t in timings)
    # Exact per-task equality for all scientific outputs, not just accuracy.
    ignore={"arm","vector_fits","feature_nnz_constructed"}
    def outputs(a):return [{k:v for k,v in r.items() if k not in ignore} for r in rows if r["arm"]==a]
    a,b,c,d=(arms[a] for a in ARMS)
    gates=dict(reset_equivalence=outputs(ARMS[0])==outputs(ARMS[1]),screen_equivalence=outputs(ARMS[2])==outputs(ARMS[3]),
        screening_vectorizer_savings=d["vector_fits"]<=.75*c["vector_fits"],
        screening_cpu_savings=d["transfer_cpu_s_median"]<=.8*c["transfer_cpu_s_median"],
        beat_shared_reset_cpu=d["transfer_cpu_s_median"]<=b["transfer_cpu_s_median"],
        accuracy_vs_reset=d["hidden_correct"]>=b["hidden_correct"]-14,
        safe_release=d["false_release"]<=b["false_release"] and d["good_release"]>=.95*b["good_release"])
    return dict(arms=arms,gates=gates,rows=len(rows),repeats=len(timings),sklearn=sklearn_version,timings=timings)

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--prepare-only",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    tasks=fixture(a.source);a.output.mkdir(parents=True,exist_ok=True)
    m=json.dumps(manifest(tasks),sort_keys=True,separators=(",",":"))+"\n"
    if a.prepare_only:(a.output/"manifest.json").write_text(m);return
    assert (a.output/"manifest.json").read_text()==m
    assert hashlib.sha256(m.encode()).hexdigest()==(ROOT/"runs/X341-dev-001/manifest.sha256").read_text().strip()
    rows,times=evaluate(tasks,1 if a.audit else REPEATS);report=summarize(rows,times)
    if a.audit:
        old=[json.loads(l) for l in (a.output/"rows.jsonl").read_text().splitlines()]
        prev=json.loads((a.output/"report.json").read_text())
        assert old==rows
        # Recompute non-timing gates and validate measured medians from retained samples.
        rebuilt=summarize(old,prev["timings"]);assert rebuilt==prev
        for k in report["gates"]:
            if "cpu" not in k:assert report["gates"][k]==prev["gates"][k]
        (a.output/"audit.json").write_text(json.dumps(dict(verified_rows=len(rows),verified_prediction_hashes=len(rows),verified_fits=sum(r["classifier_fits"] for r in rows),verified_timing_samples=len(prev["timings"])),indent=2)+"\n")
    else:
        (a.output/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
        (a.output/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
