"""Same-model paired open-domain routing calibration; no target labels in training."""
import argparse
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.clinc.evaluate import create, dataset, sha, predict
import joblib
import numpy as np
import sklearn

DOMAIN_SHA = "b947b579d3b8e74b06f93b01083d8efaff2888b43a3e362533bd88a6e1211b3a"
GRID = [-1e9] + [i/100 for i in range(-100,151)] + [1e9]

def domains(path, data):
    if sha(path) != DOMAIN_SHA:
        raise ValueError("taxonomy checksum mismatch")
    dom = json.loads(path.read_text())
    labels = [intent for v in dom.values() for intent in v]
    if len(dom)!=10 or any(len(v)!=15 for v in dom.values()) or len(set(labels))!=150 or set(labels)!={r[1] for r in data["train"]}:
        raise ValueError("taxonomy mismatch")
    return dom

def timestamp():
    return datetime.now(timezone.utc).isoformat()

def slices(d, dom, target, proxy, split):
    excluded = set(dom[target] + dom[proxy])
    known = [r for r in d[split] if r[1] not in excluded]
    unknown = [r for r in d[split] if r[1] in dom[target if split=="test" else proxy]]
    return known, unknown, d["oos_"+split]

def counts(pred, gold, mask, n, u):
    known = slice(0,n)
    shift = slice(n,n+u)
    generic = slice(n+u,None)
    return {"known_n":n, "known_accepted":int(mask[known].sum()),
            "known_correct":int((mask[known] & (pred[known]==gold[known])).sum()),
            "shift_n":u,"shift_rejected":int((~mask[shift]).sum()),
            "generic_n":len(gold)-n-u,"generic_rejected":int((~mask[generic]).sum())}

def choose(pred,gold,score,n,u,proxy):
    best = None
    for t in GRID:
        c=counts(pred,gold,score>=t,n,u)
        a=c["known_accepted"]
        if not a or 100*c["known_correct"]<95*a or 10*c["generic_rejected"]<9*c["generic_n"]:
            continue
        if proxy and 10*c["shift_rejected"]<9*u:
            continue
        key=(a,c["known_correct"],c["generic_rejected"],t)
        if best is None or key>best[0]:
            best=(key,t)
    t=best[1] if best else 1e9
    return {"threshold":t,"counts":counts(pred,gold,score>=t,n,u)}

def calibrate(d,dom,cal):
    cal.mkdir(parents=True,exist_ok=False)
    names=sorted(dom)
    report={"started_at":timestamp(),"sklearn":sklearn.__version__,"folds":{}}
    start=time.monotonic()
    for i,target in enumerate(names):
        proxy=names[(i+1)%len(names)]
        excluded=set(dom[target]+dom[proxy])
        train=[r for r in d["train"] if r[1] not in excluded]
        k,u,o=slices(d,dom,target,proxy,"val")
        assert (len(train),len(k),len(u),len(o))==(12000,2400,300,100)
        model=create("word")
        t=time.perf_counter()
        model.fit([r[0] for r in train],[r[1] for r in train])
        elapsed=time.perf_counter()-t
        p=cal/f"{i}.joblib"
        joblib.dump(model,p,compress=3)
        pred,gold,score,_,infer=predict(model,k+u+o)
        # Standard selects without proxy observations. Use same fixed score grid.
        known_generic=np.r_[np.arange(len(k)),np.arange(len(k)+len(u),len(gold))]
        standard=choose(pred[known_generic],gold[known_generic],score[known_generic],len(k),0,False)
        enhanced=choose(pred,gold,score,len(k),len(u),True)
        assert enhanced["threshold"]>=standard["threshold"]
        report["folds"][target]={"proxy":proxy,"model_sha256":sha(p),"model_bytes":p.stat().st_size,"train_seconds":elapsed,"val_inference_seconds":infer,"standard":standard,"proxy_gate":enhanced}
        print(target, standard["threshold"], enhanced["threshold"], flush=True)
        if time.monotonic()-start>300:
            raise TimeoutError("calibration budget exceeded")
    report["completed_at"]=timestamp()
    (cal/"calibration.json").write_text(json.dumps(report,indent=2)+"\n")

def test(d,dom,cal,out):
    frozen=json.loads((cal/"calibration.json").read_text())
    out.mkdir(parents=True,exist_ok=False)
    names=sorted(dom)
    labels=sorted({r[1] for r in d["train"]})
    ids={label:i for i,label in enumerate(labels)}
    report={"started_at":timestamp(),"calibration_sha256":sha(cal/"calibration.json"),"folds":{},"wall_power_w":None,"total_energy_j":None}
    for i,target in enumerate(names):
        f=frozen["folds"][target]
        p=cal/f"{i}.joblib"
        assert sha(p)==f["model_sha256"]
        model=joblib.load(p) # own locally generated artifact only
        k,u,o=slices(d,dom,target,f["proxy"],"test")
        assert (len(k),len(u),len(o))==(3600,450,1000)
        pred,gold,score,_,elapsed=predict(model,k+u+o)
        gates={"always":np.ones(len(gold),dtype=bool),"standard":score>=f["standard"]["threshold"],"proxy_gate":score>=f["proxy_gate"]["threshold"]}
        # one label byte, one two-bit acceptance byte per row; index implicit, source-derived gold.
        encoded=bytes(v for j,label in enumerate(pred) for v in (ids[label],int(gates["standard"][j])+2*int(gates["proxy_gate"][j])))
        (out/f"predictions-{i}.b64").write_text(base64.b64encode(encoded).decode()+"\n")
        report["folds"][target]={"proxy":f["proxy"],"inference_seconds":elapsed,**{name:counts(pred,gold,m,len(k),len(u)) for name,m in gates.items()}}
    report["totals"]={p:{key:sum(f[p][key] for f in report["folds"].values()) for key in report["folds"][names[0]][p]} for p in ("always","standard","proxy_gate")}
    report["completed_at"]=timestamp()
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report["totals"],indent=2))

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("stage",choices=["calibrate","test"])
    for arg in ("data","domains","cal"):ap.add_argument("--"+arg,type=Path,required=True)
    ap.add_argument("--out",type=Path)
    args=ap.parse_args()
    d=dataset(args.data); dom=domains(args.domains,d)
    if args.stage=="calibrate":calibrate(d,dom,args.cal)
    else:test(d,dom,args.cal,args.out)
