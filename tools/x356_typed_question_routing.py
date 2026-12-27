"""Typed metadata and fit-only model selection on disjoint synthetic case families."""
import argparse, collections, hashlib, json, math, time
from pathlib import Path
from tools.x355_typed_relation_compilation import CASES,tokens,jaccard,jaccard_audit,sha
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/"runs/X356-heldout-001"
METHODS=("pooled","key_prior","same_key","cross_key","naive_bayes")
def read(path):return [json.loads(l) for l in path.open()]
def js(x):return json.dumps(x,indent=2,sort_keys=True)+"\n"
def load(source):
    manifest=json.loads((DEST/"source-manifest.json").read_text())
    for name,r in manifest["files"].items():
        b=(source/name).read_bytes()
        assert hashlib.sha256(b).hexdigest()==r["sha256"] and hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==r["blob"]
    cases={r["id"]:r for r in read(source/CASES)}
    gold={r["id"]:r["gold"] for r in read(source/"data/gold.jsonl")}
    splits={};excluded={}
    for d,v in manifest["splits"].items():
        ids=sorted((k for k,r in cases.items() if r["domain"]==d),key=lambda k:sha("x356-case-v1:"+k))
        assert v=={"fit":ids[:10],"held":ids[10:]} and len(ids)==20
        splits[d]={};excluded[d]={}
        for part,ids in v.items():
            rows=[];ex=0
            for cid in ids:
                c=cases[cid]
                for k,q in c["questions"].items():
                    y=gold[cid].get(k)
                    if q["type"]!="noul" or type(y) is not bool:ex+=1;continue
                    rows.append(dict(case_id=cid,key=k,st=tokens(c["state"]),q=tokens(q["instructions"]),y=y,tie=sha(cid+":"+k)))
            splits[d][part]=rows;excluded[d][part]=ex
    return splits,excluded

def sigmoid(z):
    if z>=0:return 1/(1+math.exp(-z))
    e=math.exp(z);return e/(1+e)
class Fit:
    def __init__(self,rows,audit=False):
        self.rows=rows;self.audit=audit
        self.prior=(sum(r["y"] for r in rows)+1)/(len(rows)+2)
        self.by=collections.defaultdict(list)
        for r in rows:self.by[r["key"]].append(r)
        self.tables={}
        for k,rr in self.by.items():
            yes=sum(r["y"] for r in rr);p=(yes+2*self.prior)/(len(rr)+2)
            counts=[collections.Counter(),collections.Counter()]
            for r in rr:counts[int(r["y"])].update(r["st"])
            vocab=set(counts[0])|set(counts[1]);den=[sum(c.values())+len(vocab) for c in counts]
            self.tables[k]=(p,yes,vocab,counts,den)
    def predictions(self,row):
        q=row["q"];s=row["st"];r=self.by.get(row["key"],[]);info=self.tables.get(row["key"])
        kp=info[0] if info else self.prior;jq=jaccard_audit if self.audit else jaccard
        # Each method reports its own scoring work; selector cost is replay.
        vals={};cost={}
        def put(k,p,t0,comp=0,words=0,fallback=False):
            vals[k]=p;cost[k]={"cpu_s":time.process_time()-t0,"comparisons":comp,"word_lookups":words,"fallback":int(fallback)}
        start=time.process_time();put("pooled",self.prior,start)
        start=time.process_time();put("key_prior",kp,start,fallback=not bool(r))
        start=time.process_time()
        ranked=sorted((-jq(s,v["st"]),v["tie"],v["y"]) for v in r)[:5]
        p=(sum(v[2] for v in ranked)+2*kp)/(len(ranked)+2)
        put("same_key",p,start,comp=len(r),fallback=not bool(r))
        start=time.process_time()
        ranked=sorted((-jq(q,v["q"])*(.2+.8*jq(s,v["st"])),v["tie"],v["y"]) for v in self.rows)[:5]
        p=(sum(v[2] for v in ranked)+1)/(len(ranked)+2)
        put("cross_key",p,start,comp=len(self.rows),fallback=not bool(self.rows))
        start=time.process_time()
        if info is None or len(r)<4 or info[1] in (0,len(r)):
            put("naive_bayes",kp,start,fallback=True)
        else:
            p,_,vocab,counts,den=info
            words=sorted(s&vocab)
            if self.audit:
                loga=math.log(p)+math.fsum(math.log((counts[1][w]+1)/den[1]) for w in words)
                logb=math.log(1-p)+math.fsum(math.log((counts[0][w]+1)/den[0]) for w in words)
                z=loga-logb
            else:
                z=math.log(p/(1-p))+math.fsum(math.log((counts[1][w]+1)/(counts[0][w]+1))+math.log(den[0]/den[1]) for w in words)
            put("naive_bayes",sigmoid(z),start,words=2*len(words))
        return vals,cost

def metric(rows,k):
    assert rows
    n=len(rows);pred=[(v["predictions"][k],v["gold"]) for v in rows]
    correct=sum((p>.5)==y for p,y in pred)
    sel=[(p,y) for p,y in pred if abs(p-.5)>=.25]
    return dict(n=n,correct=correct,accuracy=correct/n,brier=math.fsum((p-y)**2 for p,y in pred)/n,
                log_loss=-math.fsum(math.log(max(1e-6,min(1-1e-6,p if y else 1-p))) for p,y in pred)/n,
                selected=len(sel),selected_wrong=sum((p>.5)!=y for p,y in sel))
def fit_select(splits,audit=False):
    result={}
    for d,parts in splits.items():
        xs=parts["fit"];rows=[]
        for cid in sorted({r["case_id"] for r in xs}):
            model=Fit([v for v in xs if v["case_id"]!=cid],audit)
            for r in xs:
                if r["case_id"]!=cid:continue
                pr,_=model.predictions(r);rows.append(dict(case_id=cid,key=r["key"],gold=r["y"],predictions=pr))
        ms={k:metric(rows,k)["brier"] for k in METHODS}
        best=min(METHODS,key=lambda k:(round(ms[k],14),METHODS.index(k)))
        result[d]={"selected":best,"fit_rows":len(rows),"loo_brier":{k:round(v,12) for k,v in ms.items()}}
    return result

def merge_cost(stats,costs):
    for k,v in costs.items():
        for a,b in v.items():stats[k][a]+=b

def run(splits,selection,audit=False):
    rows=[];stats={k:collections.Counter() for k in (*METHODS,"selector")};fit_cpu=0.
    for d,parts in splits.items():
        t=time.process_time();m=Fit(parts["fit"],audit);fit_cpu+=time.process_time()-t
        for r in parts["held"]:
            pr,cost=m.predictions(r);chosen=selection[d]["selected"];pr["selector"]=pr[chosen]
            cost["selector"]=cost[chosen].copy();merge_cost(stats,cost)
            rows.append(dict(case_id=r["case_id"],domain=d,key=r["key"],gold=r["y"],predictions=pr,key_train_count=len(m.by.get(r["key"],[])),selected=chosen))
    metrics={k:metric(rows,k) for k in (*METHODS,"selector")}
    domains={d:{k:metric([r for r in rows if r["domain"]==d],k) for k in (*METHODS,"selector")} for d in splits}
    s=metrics["selector"]
    gates={"coverage":len(rows)>=100 and len(domains)==4,"disjoint":all(not {r["case_id"] for r in v["fit"]}&{r["case_id"] for r in v["held"]} for v in splits.values()),"selector_vs_prior":s["brier"]<metrics["pooled"]["brier"],"selector_vs_cross_key":s["brier"]<metrics["cross_key"]["brier"],"accuracy":s["accuracy"]>=metrics["cross_key"]["accuracy"]}
    return rows,{"metrics":metrics,"domains":domains,"work":{k:dict(v) for k,v in stats.items()},"fit_cpu_s":fit_cpu,"selection":selection,"gates":gates}

def compare_rows(a,b):
    assert len(a)==len(b)
    for x,y in zip(a,b):
        for k,v in x.items():
            if k=="predictions":
                assert v.keys()==y[k].keys()
                assert all(abs(p-y[k][m])<1e-10 for m,p in v.items())
            else:assert v==y[k]
def compare_report(a,b):
    for k in ("metrics","domains"):
        def rec(x,y):
            if isinstance(x,dict):
                assert x.keys()==y.keys()
                for m,v in x.items():rec(v,y[m])
            else:assert abs(x-y)<1e-10
        rec(a[k],b[k])
    for k in ("selection","gates","excluded"):assert a[k]==b[k]
    for m,w in a["work"].items():
        for k in ("comparisons","word_lookups","fallback"):assert w[k]==b["work"][m][k]

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--fit-only",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    splits,excluded=load(a.source);t=time.process_time();sel=fit_select(splits,a.audit);fit_selection_cpu=time.process_time()-t
    if a.fit_only:
        (a.output/"fit-selection.json").write_text(js(sel));(a.output/"fit-selection-cost.json").write_text(js({"cpu_s":fit_selection_cpu}));return
    assert sel==json.loads((DEST/"fit-selection.json").read_text())
    rows,report=run(splits,sel,a.audit);report["excluded"]=excluded
    if a.audit:
        compare_rows(rows,read(a.output/"rows.jsonl"));compare_report(report,json.loads((a.output/"report.json").read_text()))
        (a.output/"audit.json").write_text(js({"verified_rows":len(rows),"independent_nb_and_similarity":True,"fit_only_selection_verified":True}))
    else:
        (a.output/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
        (a.output/"report.json").write_text(js(report))
    print(js(report))
if __name__=="__main__":main()
