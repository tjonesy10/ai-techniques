"""Use public natural-language BoolQ evidence pairs to test explicit composition."""
from __future__ import annotations
import argparse,collections,hashlib,json,time
from pathlib import Path
import pyarrow.parquet as pq
from tools.x333_capacity_probe import run
from tools.x271_model_probe import ROOT

BACKENDS=("dory1","inkling3")
DECISIONS=("YES_YES","YES_NO","NO_YES","NO_NO")
FACTS=("YES","NO","UNKNOWN","CONTRADICTORY")
SALT="x336-boolq-pairs-v1:"
HASH={"train":"4f028e992c0bd4df30b9f056f4946b64f5c23028034ff0ed5ea467d8538cc623","validation":"52355d11524b4b874a9b9dcc278feb10f672d52c4f4eff9872e695ede59820f8"}
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def load(src,split):
    p=src/(split+".parquet");assert hashlib.sha256(p.read_bytes()).hexdigest()==HASH[split]
    return pq.read_table(p).to_pylist()
def rotate(xs,key):
    n=int(h(key)[:2],16)%4;return xs[n:]+xs[:n]
def label(row):return "YES" if row["answer"] else "NO"
def compose(a,b):return a+"_"+b if a in FACTS[:2] and b in FACTS[:2] else None
def fixture(src):
    allrows=load(src,"validation")
    pool=sorted(enumerate(allrows),key=lambda x:h(SALT+str(x[0])))
    buckets={"YES":[],"NO":[]};seenp=set();seenq=set()
    for idx,r in pool:
        p,q=r["passage"],r["question"]
        if not 150<=len(p.encode())<=580 or not 10<=len(q.encode())<=100 or any(z in p+q for z in "\t\n\r"):continue
        if h(p) in seenp or h(q.casefold()) in seenq:continue
        c=dict(idx=idx,**r,source=h(j(r)));buckets[label(r)].append(c);seenp.add(h(p));seenq.add(h(q.casefold()))
        if min(map(len,buckets.values()))>=8:break
    out=[]
    for d in DECISIONS*2:
        a,b=d.split("_");r,s=buckets[a].pop(0),buckets[b].pop(0)
        uid=h(j([r["source"],s["source"]]))
        out.append(dict(uid=uid,a=r,b=s,gold=d))
    assert len({r[k]["idx"] for r in out for k in ("a","b")})==16
    return out
def card(row,letter):
    return f"Passage {letter}: {row['passage']} Question {letter}: {row['question']}?"
def prompt(c,arm,opts):
    if arm=="direct":
        p="Answer both independent yes/no questions from their respective passages. "+card(c["a"],"1")+" "+card(c["b"],"2")+" Give answers in question order. "
    else:
        p="Answer the yes/no question from the passage. "+card(c[arm],"1")+" Choose YES or NO; UNKNOWN if insufficient evidence, CONTRADICTORY if conflicting. "
    return p+"Options: "+" ".join(f"{l}) {s}" for l,s in zip("ABCD",opts))+" Answer:"
def prepare(src,out):
    rows=[];inputs=[]
    for i,c in enumerate(fixture(src)):
        arms=("direct","a","b");arms=arms[i%3:]+arms[:i%3]
        for arm in arms:
            opts=rotate(DECISIONS if arm=="direct" else FACTS,SALT+c["uid"]+arm)
            p=prompt(c,arm,opts);assert len(p.encode())<=1650
            key=h(c["uid"]+arm)
            rows.append(dict(key=key,uid=c["uid"],arm=arm,options=opts,prompt_sha256=h(p),source_a=c["a"]["source"],source_b=c["b"]["source"],row_a=c["a"]["idx"],row_b=c["b"]["idx"]))
            inputs.append(key+"\t"+p)
    assert len(rows)==24
    out.mkdir(parents=True,exist_ok=True)
    (out/"manifest.json").write_text(json.dumps(rows,indent=2,sort_keys=True)+"\n")
    (out/"inputs.tsv").write_text("\n".join(inputs)+"\n")
def cheap(src,cases):
    # Train only on official train; remove exact selected question OR passage overlaps.
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from scipy.sparse import hstack
    from sklearn import __version__
    import numpy as np
    train=load(src,"train")
    selected=[c[k] for c in cases for k in ("a","b")]
    qtest={x["question"].casefold().strip() for x in selected}
    ptest={x["passage"].strip() for x in selected}
    rows=[r for r in train if r["question"].casefold().strip() not in qtest and r["passage"].strip() not in ptest]
    t=time.process_time()
    qv=TfidfVectorizer(ngram_range=(1,2),max_features=12000,sublinear_tf=True)
    pv=TfidfVectorizer(ngram_range=(1,1),max_features=12000,sublinear_tf=True)
    xx=hstack([qv.fit_transform([r["question"] for r in rows]),pv.fit_transform([r["passage"] for r in rows])]).tocsr()
    model=LogisticRegression(C=1.,max_iter=300,random_state=336,solver="liblinear")
    model.fit(xx,[r["answer"] for r in rows]);training=time.process_time()-t
    t=time.process_time()
    xt=hstack([qv.transform([r["question"] for r in selected]),pv.transform([r["passage"] for r in selected])]).tocsr()
    pred=["YES" if x else "NO" for x in model.predict(xt)]
    elapsed=time.process_time()-t
    return dict(train_rows=len(rows),skipped_exact_overlaps=len(train)-len(rows),features=xx.shape[1],coefficient_bytes=model.coef_.nbytes+model.intercept_.nbytes,sklearn=__version__,training_cpu_s=training,case_cpu_s=elapsed,facts_correct=sum(p==label(r) for p,r in zip(pred,selected)),pairs_correct=sum(compose(pred[2*i],pred[2*i+1])==c["gold"] for i,c in enumerate(cases)),wrong_both_yes=sum(compose(pred[2*i],pred[2*i+1])=="YES_YES" and c["gold"]!="YES_YES" for i,c in enumerate(cases)),predictions=pred)
def score(src,out,audit=False):
    seq=fixture(src);cases={c["uid"]:c for c in seq};manifest=json.loads((out/"manifest.json").read_text());assert len(manifest)==24
    baseline=cheap(src,seq);rows=[];models={};processes={};gates={}
    for b in BACKENDS:
        p=json.loads((out/(b+".receipt.json")).read_text());assert p["exit"]==0;processes[b]=p
        lines=(out/(b+".tsv")).read_text().splitlines();assert lines[0].startswith("LOAD\t")
        raw={r.split("\t")[0]:r.split("\t")[1:] for r in lines[1:]};assert len(raw)==24
        pre=json.loads((out/(b+".preflight.json")).read_text());assert len(pre)==24 and {k:int(v) for k,v in pre}=={k:int(v[0]) for k,v in raw.items()}
        by=collections.defaultdict(dict)
        for m in manifest:
            c=cases[m["uid"]];arm=m["arm"];opts=m["options"];gold=c["gold"] if arm=="direct" else label(c[arm])
            assert m["prompt_sha256"]==h(prompt(c,arm,opts))
            nt,hexbytes,choice,cpu,wall=raw[m["key"]];assert 0<int(nt)<=1024 and choice in "ABCD"
            token=bytes.fromhex(hexbytes);native=token.decode(errors="replace").strip()
            row=dict(**m,backend=b,gold=gold,native=opts["ABCD".index(native)] if native in tuple("ABCD") else None,restricted=opts["ABCD".index(choice)],raw_sha256=hashlib.sha256(token).hexdigest(),tokens=int(nt),cpu_s=float(cpu),wall_s=float(wall))
            rows.append(row);by[m["uid"]][arm]=row
        result={}
        for mode in ("restricted","native"):
            direct=compiled=facts=both=direct_failure=wrong_d=wrong_c=unresolved=0;dtok=ctok=dcpu=ccpu=0
            for uid,arms in by.items():
                c=cases[uid];d=arms["direct"][mode];a,s=arms["a"][mode],arms["b"][mode];pred=compose(a,s)
                direct+=d==c["gold"];compiled+=pred==c["gold"];facts+=(a==label(c["a"]))+(s==label(c["b"]))
                both_correct=a==label(c["a"]) and s==label(c["b"]);both+=both_correct;direct_failure+=both_correct and d!=c["gold"]
                wrong_d+=d=="YES_YES" and c["gold"]!="YES_YES";wrong_c+=pred=="YES_YES" and c["gold"]!="YES_YES";unresolved+=pred is None
                dtok+=arms["direct"]["tokens"];ctok+=arms["a"]["tokens"]+arms["b"]["tokens"];dcpu+=arms["direct"]["cpu_s"];ccpu+=arms["a"]["cpu_s"]+arms["b"]["cpu_s"]
            result[mode]=dict(direct_correct=direct,composed_correct=compiled,facts_correct=facts,both_facts_correct=both,direct_failure_when_facts_correct=direct_failure,direct_wrong_both_yes=wrong_d,composed_wrong_both_yes=wrong_c,composed_unresolved=unresolved,direct_tokens=dtok,composed_tokens=ctok,direct_cpu_s=dcpu,composed_cpu_s=ccpu)
        r=result["restricted"];models[b]=result
        gates[b]=dict(fact_floor=r["facts_correct"]>=14,two_more_correct=r["composed_correct"]>=r["direct_correct"]+2,zero_wrong_both_yes=r["composed_wrong_both_yes"]==0,cpu_budget=r["composed_cpu_s"]<=2*r["direct_cpu_s"],beat_lexical=r["composed_correct"]>baseline["pairs_correct"])
    report=dict(cases=len(seq),constant_yes_yes=2,lexical=baseline,models=models,gates=gates,processes=processes)
    if audit:
        old=[json.loads(r) for r in (out/"rows.jsonl").read_text().splitlines()];prev=json.loads((out/"report.json").read_text());assert old==rows
        assert all(prev[k]==report[k] for k in ("cases","constant_yes_yes","models","gates","processes"))
        assert all(prev["lexical"][k]==baseline[k] for k in baseline if not k.endswith("_cpu_s"))
        (out/"audit.json").write_text(json.dumps({"verified_readouts":len(rows),"verified_choices":len(rows)*2,"verified_lexical_predictions":16},indent=2)+"\n")
    else:
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path);p.add_argument("--backend",choices=BACKENDS);p.add_argument("--prepare-only",action="store_true");p.add_argument("--score",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    if a.score or a.audit:score(a.source,a.output,a.audit)
    else:
        prepare(a.source,a.output)
        if not a.prepare_only:
            assert (a.output/"manifest.json").read_bytes()==(ROOT/"runs/X336-dev-001/manifest.json").read_bytes()
            raise SystemExit(run(a.workspace,a.output,a.backend))
