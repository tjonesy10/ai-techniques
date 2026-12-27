"""Paired low/high-information, order-swapped frozen model forecast test."""
import argparse, hashlib, json, math, statistics, sys
from pathlib import Path
from tools.x353_exact_query_value import source_verified, scalar_world, grouped, HIDDEN, LOSSES, terminal
from tools.x344_answerability_interface import run as run_llm, STATES, BACKENDS

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/"runs/X354-heldout-001"
SEED=35420261227
SALT="x354-frozen-forecast:"
REGIMES=("low","high")
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def js(x):return json.dumps(x,indent=2,sort_keys=True)+"\n"
def mean(xs):return statistics.fmean(xs)

def prepare(source):
    source_verified(source)
    sys.path.insert(0,str(source/"src"))
    import numpy as np
    from probabilitybench.tasks.world import RichFiniteWorld
    w=RichFiniteWorld("paper_review",nuisance_count=0)
    state=scalar_world()
    tables=[grouped(state,h) for h in (HIDDEN[0],HIDDEN[2])]
    type_prior=grouped(state,tuple(range(1,9)))
    prior=math.fsum(m*p for m,p in state.values())
    global_priors={"uniform":.5,"population":prior}
    full,high=[w.generate_dataset(12,[w.core_keys[j] for j in hidden],np.random.default_rng(SEED)) for hidden in (HIDDEN[0],HIDDEN[2])]
    manifest=[];lines=[]
    for i,(lo,hi) in enumerate(zip(full,high,strict=True)):
        assert lo.case_id==hi.case_id and lo.true_outcome==hi.true_outcome
        assert all(lo.visible[k]==v for k,v in hi.visible.items())
        assert set(hi.visible)==set(lo.visible)-{"novelty","validity"}
        for regime,j,case in (("low",0,lo),("high",1,hi)):
            codes=[]
            for k in w.core_keys:
                if k not in case.visible:codes.append(None);continue
                v=case.visible[k]
                code=sum(v>=th for th in (2.5,3.5)) if k in ("evidence","clarity") else w.core_field_values[k].index(v)
                assert code==w.core_code(k,v)
                codes.append(code)
            p=tables[j][tuple(codes)][1]
            assert abs(p-case.posterior["accept"])<1e-10
            tp=type_prior[(codes[0],)+(None,)*8][1]
            memo="; ".join(k.replace("_"," ")+": "+(f"{v} out of 5" if k in ("evidence","clarity") else str(v)) for k,v in case.visible.items())
            for order in ((i+j)%2,1-(i+j)%2):
                opts=["ACCEPT","REJECT"] if order==0 else ["REJECT","ACCEPT"]
                prompt="Predict the eventual decision in a synthetic paper review. Some details may be unavailable. Do not make your own review decision. Memo: "+memo+". Which eventual outcome is more likely? Options: "+" ".join(f"{a}) {b}" for a,b in zip("AB",opts))+" Answer:"
                key=sha(SALT+case.case_id+regime+str(order))
                m=dict(key=key,case_id=case.case_id,index=i,regime=regime,order=order,visible=case.visible,codes=codes,p=p,sampled=case.true_outcome,options=opts,prompt_sha256=sha(prompt),priors={**global_priors,"type_prior":tp})
                manifest.append(m);lines.append(key+"\t2\t"+prompt)
    assert len(manifest)==len(set(m["key"] for m in manifest))==48
    return {"seed":SEED,"model_pins":{b:list(STATES[b]) for b in BACKENDS},"rows":manifest},"\n".join(lines)+"\n"

def restricted_prob(a,b):
    z=max(a,b); x=math.exp(a-z); y=math.exp(b-z); return x/(x+y)

def score_prob(p,q,label):
    assert 0<=p<=1 and 0<=q<=1
    clipped=max(1e-6,min(1-1e-6,q))
    kl=sum(v*math.log(v/w) for v,w in ((p,clipped),(1-p,1-clipped)) if v>0)
    pred=q>.5
    regret={}
    for A,R in LOSSES:
        loss=A*(1-p) if q>A/(A+R) else R*p
        regret[f"{A}/{R}"]=loss-terminal(p,A,R)[0]
    return {"mse":(p-q)**2,"brier":p*(1-q)**2+(1-p)*q*q,"kl":kl,
            "accuracy":float(pred==(label=="accept")),"expected_error":(1-p) if pred else p,"regret":regret}

def aggregate(rows):
    scores=[score_prob(p,q,label) for p,q,label in rows]
    result={k:mean(s[k] for s in scores) for k in ("mse","brier","kl","accuracy","expected_error")}
    result["regret"]={k:mean(s["regret"][k] for s in scores) for k in scores[0]["regret"]}
    result["mean_regret"]=mean(result["regret"].values())
    result["n"]=len(scores)
    return result

def parse_raw(out,b,manifest,allow_partial=False):
    receipt=json.loads((out/(b+".receipt.json")).read_text())
    lines=(out/(b+".tsv")).read_text().splitlines();assert lines[0].startswith("LOAD\t")
    raw={l.split("\t")[0]:l.split("\t")[1:] for l in lines[1:]}
    assert len(raw)==len(lines)-1 and list(raw)==[m["key"] for m in manifest[:len(raw)]]
    pf=dict(json.loads((out/(b+".preflight.json")).read_text()))
    assert set(pf)=={m["key"] for m in manifest}
    if not allow_partial:assert receipt["exit"]==0 and len(raw)==48
    rows=[]
    for m in manifest[:len(raw)]:
        n,hx,ch,ct,wt,z1,z2,zn=raw[m["key"]];z=list(map(float,[z1,z2,zn]))
        assert ch in ("A","B") and z["AB".index(ch)]==max(z[:2]) and all(math.isfinite(x) for x in z)
        assert 0<int(n)<=1024 and int(n)==int(pf[m["key"]])
        assert all(math.isfinite(float(x)) and float(x)>=0 for x in (ct,wt))
        q=restricted_prob(z[m["options"].index("ACCEPT")],z[m["options"].index("REJECT")])
        rows.append(dict(**m,backend=b,q=q,label_logits=z[:2],normalizer=z[2],cpu_s=float(ct),wall_s=float(wt),tokens=int(n),native_sha256=hashlib.sha256(bytes.fromhex(hx)).hexdigest()))
    return rows,receipt

def calc(rows):
    assert len(rows)==48
    by={}
    for row in rows:by.setdefault((row["case_id"],row["regime"]),{})[row["order"]]=row
    assert len(by)==24 and all(set(v)=={0,1} for v in by.values())
    result={}
    for regime in (*REGIMES,"pooled"):
        data=[v for k,v in by.items() if regime=="pooled" or k[1]==regime]
        forecasts={}
        for v in data:
            a,b=v[0],v[1]
            assert a["p"]==b["p"] and a["sampled"]==b["sampled"]
            ps={**a["priors"],"oracle":a["p"],"order0":a["q"],"order1":b["q"],"average":(a["q"]+b["q"])/2}
            for name,q in ps.items():forecasts.setdefault(name,[]).append((a["p"],q,a["sampled"]))
        result[regime]={k:aggregate(v) for k,v in forecasts.items()}
        result[regime]["order_gap"]=mean(abs(v[0]["q"]-v[1]["q"]) for v in data)
        result[regime]["actual_cpu_s"]=sum(r["cpu_s"] for v in data for r in v.values())
    p=result["pooled"]
    result["gates"]={"pooled_mse":p["average"]["mse"]<p["type_prior"]["mse"],"both_regime_mse":all(result[k]["average"]["mse"]<result[k]["type_prior"]["mse"] for k in REGIMES),"order_gap":p["order_gap"]<=.1,"regret":p["average"]["mean_regret"]<p["type_prior"]["mean_regret"],"sampled_accuracy":p["average"]["accuracy"]>=p["type_prior"]["accuracy"]}
    return result

def score(source,out,audit=False):
    m,inputs=prepare(source)
    assert m==json.loads((DEST/"manifest.json").read_text())
    assert inputs==(out/"inputs.tsv").read_text()
    rows=[];report={}
    for b in BACKENDS:
        a,receipt=parse_raw(out,b,m["rows"])
        report[b]=dict(**calc(a),process=receipt);rows+=a
    if audit:
        assert rows==[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
        assert report==json.loads((out/"report.json").read_text())
        (out/"audit.json").write_text(js({"verified_llm_rows":96,"verified_label_logits":192,"verified_prompts":48,"verified_exact_posteriors":24}))
    else:
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
        (out/"report.json").write_text(js(report))
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",required=True,type=Path);p.add_argument("--output",required=True,type=Path)
    p.add_argument("--prepare",action="store_true");p.add_argument("--backend",choices=BACKENDS);p.add_argument("--workspace",type=Path);p.add_argument("--audit",action="store_true")
    a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
    if a.prepare:
        m,inp=prepare(a.source);(a.output/"manifest.json").write_text(js(m));(a.output/"inputs.tsv").write_text(inp);return
    if a.backend:
        m,inp=prepare(a.source);assert m==json.loads((DEST/"manifest.json").read_text());assert inp==(a.output/"inputs.tsv").read_text()
        raise SystemExit(run_llm(a.workspace,a.output,a.backend))
    print(js(score(a.source,a.output,a.audit)))
if __name__=="__main__":main()
