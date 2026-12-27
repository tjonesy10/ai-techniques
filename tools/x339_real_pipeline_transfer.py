"""Real text classification pipeline selection, with disjoint label groups."""
from __future__ import annotations
import argparse,collections,hashlib,json,time
from pathlib import Path
import pyarrow.parquet as pq
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
from sklearn import __version__ as sklearn_version
SALT="x339-real-pipeline-v1:"
HASH={"banking-test.parquet":"1f40f777c33f0edfa6c530ff84fe2878db6490838c12d22d036f626948905341","banking-train.parquet":"8dc89b87a188509c42cce5a086e8f7c1ff4a225bdd9ae3f23e6cdfa5806e363a","clinc.json":"36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0"}
ARMS=("reset","guarded","screen")
CANDIDATES=tuple((f,m) for f in ("word1","word12","char35","char24") for m in ("lr","nb"))
def h(s):return hashlib.sha256(str(s).encode()).hexdigest()
def norm(s):return " ".join(s.casefold().split())
def read(src):
    for f,v in HASH.items():assert hashlib.sha256((src/f).read_bytes()).hexdigest()==v
    b={s:[(r["text"],str(r["label"])) for r in pq.read_table(src/f"banking-{s}.parquet").to_pylist()] for s in ("train","test")}
    c=json.loads((src/"clinc.json").read_text());return {"banking":b,"clinc":{s:[tuple(r) for r in c[s]] for s in ("train","test")}}
def fixture(src):
    data=read(src);families={}
    for source,ds in data.items():
        tr,te=ds["train"],ds["test"]
        # Drop any duplicated normalized text in either split, including cross-label duplicates.
        counts=collections.Counter(norm(x) for x,y in tr+te)
        by={}
        for split,rs in ds.items():
            g=collections.defaultdict(list)
            for i,(x,y) in enumerate(rs):
                n=norm(x)
                if counts[n]==1:g[y].append(dict(text=x,label=y,idx=i,source_sha256=h(x)))
            by[split]=g
        eligible=[label for label,rs in by["train"].items() if len(rs)>=24 and len(by["test"][label])>=16]
        eligible.sort(key=lambda y:h(SALT+source+y));assert len(eligible)>=64
        groups=[]
        for g in range(8):
            labels=eligible[8*g:8*g+8];train=[];dev=[];witness=[];hidden=[]
            for y in labels:
                t=sorted(by["train"][y],key=lambda r:h(SALT+source+"train"+str(r["idx"])))[:24]
                e=sorted(by["test"][y],key=lambda r:h(SALT+source+"test"+str(r["idx"])))[:16]
                train+=t[:16];dev+=t[16:];witness+=e[:4];hidden+=e[4:]
            groups.append(dict(uid=f"{source}-{g}",source=source,labels=labels,train=train,dev=dev,witness=witness,hidden=hidden))
        families[source]=groups
    seq=[]
    for i in range(0,8,2):seq+=families["banking"][i:i+2]+families["clinc"][i:i+2]
    assert len(seq)==16 and len({r["source_sha256"] for t in seq for s in ("train","dev","witness","hidden") for r in t[s]})==16*320
    return seq
def manifest(tasks):
    return [dict(uid=t["uid"],source=t["source"],labels=t["labels"],splits={s:[{k:r[k] for k in ("idx","label","source_sha256")} for r in t[s]] for s in ("train","dev","witness","hidden")}) for t in tasks]
def classifier(c):
    f,m=c;kwargs={"analyzer":"word","ngram_range":(1,1) if f=="word1" else (1,2)} if f.startswith("word") else {"analyzer":"char","ngram_range":(3,5) if f=="char35" else (2,4)}
    return make_pipeline(TfidfVectorizer(**kwargs,sublinear_tf=True,max_features=8000),LogisticRegression(C=4.,max_iter=250,random_state=339,solver="liblinear") if m=="lr" else MultinomialNB(alpha=.2))
def fit(c,rows):
    f=classifier(c);f.fit([r["text"] for r in rows],[r["label"] for r in rows]);return f
def correct(f,rows):return sum(a==r["label"] for a,r in zip(f.predict([r["text"] for r in rows]),rows))
def full_fit(task,c):
    f=fit(c,task["train"]);return (c,correct(f,task["dev"]),f)
def screen(task):
    train=[];valid=[]
    for i in range(8):
        train+=task["train"][16*i:16*i+3];valid+=task["train"][16*i+3:16*i+4]
    ranked=[(c,correct(fit(c,train),valid)) for c in CANDIDATES]
    return [c for c,_ in sorted(ranked,key=lambda x:(-x[1],x[0]))[:2]],ranked
def evaluate(tasks):
    prev={a:None for a in ARMS};rows=[];timing={a:0. for a in ARMS};scoring_cpu=0.;start=time.perf_counter()
    for i,t in enumerate(tasks):
        for a in ARMS:
            s=time.process_time();prior=prev[a];sr=[];ordered=sorted(CANDIDATES,key=lambda c:h(SALT+t["uid"]+str(c)))
            if i==0:choose=ordered
            elif a=="reset":choose=ordered[:4]
            elif a=="guarded":choose=([c for c in ordered if c[0]==prior]+[c for c in ordered if c[0]!=prior])[:4]
            else:choose,sr=screen(t)
            fs=[full_fit(t,c) for c in choose]
            c,dev,f=min(fs,key=lambda x:(-x[1],x[0]));prev[a]=c[0] if dev>=42 else None
            proposed=dev>=42 # >=65% of 64
            w=correct(f,t["witness"]) if proposed else None
            released=proposed and w>=21 # >=65% of 32
            timing[a]+=time.process_time()-s
            s=time.process_time();held=correct(f,t["hidden"]);good=held>=63 # >=65% of 96
            scoring_cpu+=time.process_time()-s
            rows.append(dict(task=t["uid"],source=t["source"],step=i,arm=a,shift=i>0 and t["source"]!=tasks[i-1]["source"],prior=prior,selected=list(c),screen_rank=[[list(k),v] for k,v in sr],full_scores=[[list(k),v] for k,v,_ in fs],dev_correct=dev,witness_correct=w,hidden_correct=held,good=good,dev_release=proposed,witness_release=released,good_release=released and good,false_release=released and not good,work_rows=len(sr)*32+len(fs)*192+32*int(proposed),full_fits=len(fs),screen_fits=len(sr)))
    return rows,dict(decision_cpu_s=timing,hidden_scoring_cpu_s=scoring_cpu,elapsed_s=time.perf_counter()-start,sklearn=sklearn_version)
def summarize(rows):
    arms={}
    for a in ARMS:
        arms[a]={}
        for group,pred in (("transfer",lambda r:r["step"]>0),("shift",lambda r:r["shift"]),("repeat",lambda r:r["step"]>0 and not r["shift"]),("warmup",lambda r:r["step"]==0)):
            rr=[r for r in rows if r["arm"]==a and pred(r)]
            arms[a][group]=dict(tasks=len(rr),**{k:sum(r[k] for r in rr) for k in ("hidden_correct","good","dev_release","witness_release","good_release","false_release","work_rows","full_fits","screen_fits")})
    z=arms["reset"]["transfer"];s=arms["screen"]["transfer"];g=arms["guarded"]["transfer"]
    gates=dict(screen_accuracy_vs_reset=s["hidden_correct"]>=z["hidden_correct"]-14,screen_accuracy_vs_guarded=s["hidden_correct"]>=g["hidden_correct"]-14,work_rows_vs_reset=s["work_rows"]<=z["work_rows"],shift_accuracy_vs_reset=arms["screen"]["shift"]["hidden_correct"]>=arms["reset"]["shift"]["hidden_correct"]-7,false_release_vs_reset=s["false_release"]<=z["false_release"],good_release_vs_reset=s["good_release"]>=.95*z["good_release"])
    return dict(arms=arms,gates=gates,rows=len(rows))
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--prepare-only",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    t=fixture(a.source);a.output.mkdir(parents=True,exist_ok=True);f=a.output/"manifest.json"
    content=json.dumps(manifest(t),sort_keys=True,separators=(",",":"))+"\n"
    if a.prepare_only:f.write_text(content);return
    assert f.read_text()==content
    assert hashlib.sha256(content.encode()).hexdigest()==(Path(__file__).resolve().parents[1]/"runs/X339-dev-001/manifest.sha256").read_text().strip()
    rows,timing=evaluate(t);report=summarize(rows)
    if a.audit:
        old=[json.loads(l) for l in (a.output/"rows.jsonl").read_text().splitlines()];prev=json.loads((a.output/"report.json").read_text());assert old==rows and all(prev[k]==report[k] for k in report)
        (a.output/"audit.json").write_text(json.dumps(dict(verified_rows=len(rows),verified_fits=sum(r["full_fits"]+r["screen_fits"] for r in rows),verified_candidate_rows=sum(r["work_rows"] for r in rows)),indent=2)+"\n")
    else:
        (a.output/"report.json").write_text(json.dumps({**report,"timing":timing},indent=2)+"\n");(a.output/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
