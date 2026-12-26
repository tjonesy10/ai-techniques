"""Learn gate on out-of-fold exact errors, not on test outcomes."""
import argparse, hashlib, json, math, pickle, resource, time
from pathlib import Path
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LogisticRegression
from tools.x292_mutation import load, fit, choices, read, words, h
from tools.x292_mutation_pins import TRAIN
from tools.x293_mutation_model import MODEL_HASH
TEST={'dialogues_010.json':'b4fc2c16d0cb46e14d0def357f4a941ee61fad3c6c8dd430ac8bae6145f1e4d0','dialogues_011.json':'1c2e312ce653bdd4ba1fe74b44ef20b36bab74b8ccf7bc2e591c632d5492a21b','dialogues_012.json':'30ccd033dfeb5032cb74ca237ee4679fb00abf9b2e21b0c686da543ec3ac8ca6','schema.json':'0b4af32e01695aec4788681fe6b22fb7ee908907269f5ac7167d01f4c4132bcb'}
PS=("confidence","novel","supported","correct")
def prior_states(base,pins):
    out={}
    for name,sha in pins.items():
        if name=="schema.json":continue
        for d in read(base/name,sha):
            prev={}
            for n,t in enumerate(d["turns"]):
                if t["speaker"]!="USER":continue
                for f in t["frames"]:
                    s=f["service"];out[(d["dialogue_id"]+"|"+str(n),s)]=prev.get(s,{})
                    prev[s]=f["state"]["slot_values"]
    return out
def feat(r,q,prior):
    candidate=q["policies"]["factorized"]
    if candidate is None:return None,False
    k,a,b=candidate["value"];v=r["target"][a:b];value=v.casefold()
    same=value in {x.casefold() for x in prior.get(k,[])}
    other=any(value in {x.casefold() for x in vs} for field,vs in prior.items() if field!=k)
    top=q["top"];f=q["pairs"]
    pair_scores=sorted((x[3] for x in f if x[:2]==[a,b]),reverse=True)
    uw=words(r["target"]);hw=words(r["history"]);fw=words(k+" "+r["fields"][k]);vw=words(v)
    ft=dict(confidence=candidate["score"],span=top[0][0],span_margin=top[0][0]-top[1][0] if len(top)>1 else 0,
            slot=pair_scores[0],slot_margin=pair_scores[0]-pair_scores[1] if len(pair_scores)>1 else 0,
            joint_agree=int(candidate["value"]==q["policies"]["joint"]["value"]),prior_same=int(same),prior_other=int(other),prior_present=int(k in prior),
            prior_count=len(prior),fields=len(r["fields"]),span_log=math.log1p(q["span_count"]),target_len=len(r["target"])/100,
            hist_len=len(r["history"])/100,frac=len(v)/max(1,len(r["target"])),digits=int(any(c.isdigit() for c in v)),
            target_q=int("?" in r["target"]),history_q=int("?" in r["history"]),
            field_target=len(fw&uw),field_history=len(fw&hw),field_span=len(fw&vw),user_prior=len(uw&hw))
    for w in sorted(uw)[:20]:ft["u:"+w]=1
    for w in sorted(hw)[:20]:ft["h:"+w]=1
    for w in sorted(fw)[:12]:ft["f:"+w]=1
    return ft,same

def proposal_model(rows):return fit(rows)[:3]
def gate_training(rows,prior):
    fx=[];ys=[];yc=[];folds=[]
    for i in range(4):
        t=time.perf_counter();c=time.process_time()
        train=[r for r in rows if int(h("x294-oof:"+r["dialogue"]),16)%4!=i]
        valid=[r for r in rows if int(h("x294-oof:"+r["dialogue"]),16)%4==i]
        assert not {r["dialogue"] for r in train}&{r["dialogue"] for r in valid}
        H,sm,pm=proposal_model(train);fit_cpu=time.process_time()-c;digest=hashlib.sha256(pickle.dumps((H,sm,pm),protocol=5)).hexdigest();finger=hashlib.sha256();positive=0;supports=0
        for r in valid:
            q=choices(r,H,sm,pm);f,same=feat(r,q,prior[(r["key"],r["service"])])
            p=q["policies"]["factorized"];actual=r["gold"] is not None;correct=p is not None and p["value"]==r["gold"]
            # Hash IDs, proposals and gold-derived booleans only; do not serialize features.
            finger.update(json.dumps([r["key"],None if p is None else p["value"],actual,correct,same],separators=(",",":")).encode())
            if f is not None:fx.append(f);ys.append(actual);yc.append(correct)
            positive+=correct;supports+=actual
        folds.append(dict(fold=i,train=len(train),valid=len(valid),valid_dialogues=len({r["dialogue"] for r in valid}),
                          positive=positive,supported=supports,model_sha256=digest,receipt_sha256=finger.hexdigest(),fit_cpu_s=fit_cpu,cpu_s=time.process_time()-c,wall_s=time.perf_counter()-t))
    H=FeatureHasher(n_features=2**16,input_type="dict");X=H.transform(fx);heads=[];t=time.perf_counter();c=time.process_time()
    for y in (ys,yc):
        m=LogisticRegression(solver="liblinear",C=1,class_weight="balanced",random_state=0,max_iter=200).fit(X,y);heads.append(m)
    return (H,*heads),folds,dict(rows=len(fx),supported=sum(ys),correct=sum(yc),cpu_s=time.process_time()-c,wall_s=time.perf_counter()-t)

def evaluate(rows,prior,proposal,heads):
    H,sm,pm=proposal;G,support,correct=heads;out=[]
    for r in rows:
        q=choices(r,H,sm,pm);f,same=feat(r,q,prior[(r["key"],r["service"])]);p=q["policies"]["factorized"]
        scores={k:None for k in PS}
        if f is not None:
            x=G.transform([f]);scores={"confidence":p["score"],"novel":None if same else p["score"],
                                        "supported":round(float(support.decision_function(x)[0]),12),
                                        "correct":round(float(correct.decision_function(x)[0]),12)}
        out.append(dict(key=r["key"],service=r["service"],file=r["file"],stratum=r["stratum"],gold=r["gold"],
                        pred=None if p is None else p["value"],span_sha256=None if p is None else p["span_sha256"],same_value=same,scores=scores))
    return out

def get_threshold(rows,p):
    bins={}
    for r in rows:
        s=r["scores"][p]
        if s is not None:
            n,c=bins.get(s,(0,0));bins[s]=(n+1,c+(r["pred"]==r["gold"] and r["pred"] is not None))
    n=c=0;chosen=None
    for s,(count,correct) in sorted(bins.items(),reverse=True):
        n+=count;c+=correct
        if n>=20 and 100*c>=95*n:chosen=s
    return chosen

def score(rows,p,th):
    supp=sum(x["gold"] is not None for x in rows);eligible=[x for x in rows if th is not None and x["scores"][p] is not None and x["scores"][p]>=th]
    correct=sum(x["pred"] is not None and x["pred"]==x["gold"] for x in eligible)
    return dict(total=len(rows),supported=supp,raw_exact=sum(x["pred"] is not None and x["pred"]==x["gold"] for x in rows),
                releases=len(eligible),correct=correct,wrong=len(eligible)-correct,precision=correct/len(eligible) if eligible else None,recall=correct/supp if supp else None)
def ranked(rows,p):
    def key(r):
        tie=h("x294-review:"+r["key"])
        if p=="hash":return (0,0,tie)
        v=r["scores"][p]
        return (v is None,-v if v is not None else 0,tie)
    return sorted(rows,key=key)
def review(rows,p):
    n=len(rows)//10;chosen=ranked(rows,p)[:n];correct=sum(r["pred"] is not None and r["pred"]==r["gold"] for r in chosen)
    return dict(budget=n,correct=correct,wrong_proposal=sum(r["pred"] is not None and r["pred"]!=r["gold"] for r in chosen),
                unavailable=sum(r["pred"] is None for r in chosen),precision=correct/n if n else None,
                recall=correct/sum(r["gold"] is not None for r in rows) if any(r["gold"] is not None for r in rows) else None,order_sha256=h("|".join(r["key"] for r in chosen)))
def run(train,test,out):
    t=time.perf_counter();c=time.process_time();out.mkdir(parents=True,exist_ok=True)
    tr=load(train,TRAIN,"development");a=[r for r in tr if r["split"]=="train"];cal=[r for r in tr if r["split"]=="cal"];prior=prior_states(train,TRAIN)
    heads,folds,gcost=gate_training(a,prior);gbytes=pickle.dumps(heads,protocol=5)
    tt=time.perf_counter();cc=time.process_time();proposal=proposal_model(a);pbytes=pickle.dumps(proposal,protocol=5);assert hashlib.sha256(pbytes).hexdigest()==MODEL_HASH
    cost={"full_fit":{"cpu_s":time.process_time()-cc,"wall_s":time.perf_counter()-tt},"gate_fit":gcost}
    sets={}
    for split in ("cal","test"):
        if split=="test":
            te=load(test,TEST,"test");assert not {r["dialogue"] for r in te}&{r["dialogue"] for r in tr}
            prior=prior_states(test,TEST)
        tt=time.perf_counter();cc=time.process_time()
        rows=evaluate(cal if split=="cal" else te,prior,proposal,heads);sets[split]=rows
        cost[split]=dict(cpu_s=time.process_time()-cc,wall_s=time.perf_counter()-tt)
        if split=="cal":
            thresh={p:get_threshold(rows,p) for p in PS};(out/"thresholds.json").write_text(json.dumps(thresh,sort_keys=True)+"\n")
        (out/(split+".jsonl")).write_text("".join(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n" for r in rows))
    metrics={s:{p:score(rows,p,thresh[p]) for p in PS} for s,rows in sets.items()}
    views={s:[r for r in sets["test"] if r["service"]==s] for s in sorted({r["service"] for r in sets["test"]})}
    seen=sorted({r["service"] for r in a})
    report=dict(train_count=len(a),cal_count=len(cal),test_count=len(te),training_services=seen,folds=folds,cost=cost,metrics=metrics,thresholds=thresh,
                review={p:review(sets["test"],p) for p in (*PS,"hash")},by_service={s:{p:score(rs,p,thresh[p]) for p in PS} for s,rs in views.items()},
                by_seen={s:{p:score([r for r in sets["test"] if (r["service"] in seen)==(s=="seen")],p,thresh[p]) for p in PS} for s in ("seen","unseen")},
                model_bytes=len(pbytes),head_bytes=len(gbytes),head_sha256=hashlib.sha256(gbytes).hexdigest(),cpu_s=time.process_time()-c,wall_s=time.perf_counter()-t,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--train",type=Path,required=True);p.add_argument("--test",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();run(a.train,a.test,a.output)
