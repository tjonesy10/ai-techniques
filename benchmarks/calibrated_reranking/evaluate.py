"""Calibration split for cheap reranking; compare real Qwen on fresh fixed subsample."""
import argparse,json,random,socket,subprocess,sys,time
from datetime import datetime,timezone
from hashlib import sha256
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from benchmarks.clinc.evaluate import create,dataset,DATA_SHA
from benchmarks.model_reranking.evaluate import THRESHOLD,build_case,prompt
from benchmarks.model_memory.evaluate import request,MODEL_SHA
import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import joblib

METHODS=("svm","nearest","logistic")
TARGETS=(0.5,0.9)
SEED=3801

def stamp():return datetime.now(timezone.utc).isoformat()
def digest(p):return sha256(p.read_bytes()).hexdigest()

def train(data):
    xs,ys=zip(*data["train"])
    word,hybrid=create("word"),create("wordchar")
    word.fit(xs,ys);hybrid.fit(xs,ys)
    assert np.array_equal(word.classes_,hybrid.classes_)
    return word,hybrid

def extract(word,hybrid,trainrows,rows):
    texts=[r[0] for r in rows];ws=word.decision_function(texts);hs=hybrid.decision_function(texts)
    idx=np.flatnonzero(ws.max(1)<THRESHOLD)
    w=word.named_steps["features"];tr=w.transform([r[0] for r in trainrows]);x=w.transform(texts)
    groups={l:np.flatnonzero(np.array([r[1] for r in trainrows])==l) for l in word.classes_}
    result=[]
    for start in range(0,len(idx),64):
        batch=idx[start:start+64];sim=(x[batch]@tr.T).toarray()
        for i,ss in zip(batch,sim):
            order=np.argsort(-ws[i],kind="stable")[:3]
            hsmax=float(hs[i].max());wmax=float(ws[i,order[0]])
            candidates=[]
            for rank,j in enumerate(order):
                label=str(word.classes_[j]);best=np.sort(ss[groups[label]])[-2:][::-1]
                features=[rank,float(ws[i,j]),wmax-float(ws[i,j]),float(ws[i,order[0]]-ws[i,order[1]]),
                          float(best[0]),float(best[1]),float(hs[i,j]),hsmax-float(hs[i,j]),int(np.sum(hs[i]>hs[i,j])),
                          len(texts[i].split())]
                candidates.append({"label":label,"x":features})
            result.append({"index":int(i),"gold":rows[i][1],"candidates":candidates})
    return result,ws,tr

def predictions(rows,reranker):
    result=[]
    for r in rows:
        c=r["candidates"];probs=reranker.predict_proba([v["x"] for v in c])[:,1]
        best=int(np.argmax(probs));near=max(c,key=lambda v:v["x"][4])
        result.append(dict(index=r["index"],gold=r["gold"],top3=[v["label"] for v in c],
               svm=[c[0]["label"],c[0]["x"][1]],nearest=[near["label"],near["x"][4]],
               logistic=[c[best]["label"],float(probs[best])]))
    return result

def decision(r,m,t):return r[m][0] if r[m][1]>=t else "oos"
def counts(rows,m,t):
    c=Counter()
    for r in rows:
        g=r["gold"];p=decision(r,m,t)
        if g=="oos":c["oos_refused" if p=="oos" else "oos_false"]+=1
        elif p=="oos":c["known_abstain"]+=1
        elif p==g:c["known_correct"]+=1
        else:c["known_wrong"]+=1
    return dict(c)

def select_threshold(rows,m,target):
    oos=sum(r["gold"]=="oos" for r in rows)
    best=None
    for t in [-1e9,*sorted({r[m][1] for r in rows}),1e9]:
        c=counts(rows,m,t);a=c.get("known_correct",0);b=c.get("known_wrong",0)
        if c.get("oos_refused",0)<target*oos or a+b==0 or a/(a+b)<.8:continue
        key=(a,-b,c.get("oos_refused",0),t)
        if best is None or key>best[0]:best=(key,t)
    return best[1] if best else 1e9

def calibrate(data,cal):
    start=stamp();cal.mkdir(parents=True,exist_ok=False)
    w,h=train(data);val=data["val"]+data["oos_val"]
    rows,_,_=extract(w,h,data["train"],val)
    fit=[r for r in rows if r["index"]%2==0];gate=[r for r in rows if r["index"]%2==1]
    rr=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=1000,random_state=42))
    rr.fit([c["x"] for r in fit for c in r["candidates"]],
           [int(c["label"]==r["gold"]) for r in fit for c in r["candidates"]])
    pred=predictions(gate,rr)
    thresholds={m:{str(t):select_threshold(pred,m,t) for t in TARGETS} for m in METHODS}
    for name,obj in (("word",w),("hybrid",h),("reranker",rr)):joblib.dump(obj,cal/(name+".joblib"),compress=3)
    result={"started_at":start,"completed_at":stamp(),"dataset_sha":DATA_SHA,
            "fit_n":len(fit),"gate_n":len(gate),"thresholds":thresholds,
            "validation":{m:{str(t):counts(pred,m,thresholds[m][str(t)]) for t in TARGETS} for m in METHODS},
            "hashes":{n:digest(cal/(n+".joblib")) for n in ("word","hybrid","reranker")},"sklearn":sklearn.__version__}
    (cal/"calibration.json").write_text(json.dumps(result,indent=2)+"\n")
    (cal/"gate_rows.jsonl").write_text("".join(json.dumps(r)+"\n" for r in pred))
    print(json.dumps(result,indent=2),flush=True)

def evaluate(data,cal,prior,server,model,out):
    start=stamp();frozen=json.loads((cal/"calibration.json").read_text())
    assert frozen["dataset_sha"]==DATA_SHA and digest(model)==MODEL_SHA
    for n in ("word","hybrid","reranker"):assert digest(cal/(n+".joblib"))==frozen["hashes"][n]
    w,h,rr=[joblib.load(cal/(n+".joblib")) for n in ("word","hybrid","reranker")]
    test=data["test"]+data["oos_test"];raw,ws,tr=extract(w,h,data["train"],test)
    previous=set(json.loads(prior.read_text())["sample"])
    assert len(previous)==48
    rows=[r for r in predictions(raw,rr) if r["index"] not in previous]
    by={r["index"]:r for r in rows};ids=[]
    for a,b in ((0,4500),(4500,5500)):
        s=[i for i in by if a<=i<b];random.Random(SEED+a).shuffle(s);ids+=s[:24]
    assert len(ids)==48
    out.mkdir(parents=True,exist_ok=False)
    (out/"cheap_rows.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows))
    (out/"selection.json").write_text(json.dumps({"sample":ids,"prior_sha":digest(prior),"prior_indices":sorted(previous)},indent=2)+"\n")
    with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    base=f"http://127.0.0.1:{port}"
    cmd=[str(server),"-m",str(model),"-c","4096","-t","4","-ngl","0","--parallel","1","--host","127.0.0.1","--port",str(port),"--no-webui","--no-cache-prompt"]
    with (out/"server.log").open("w") as log:
        proc=subprocess.Popen(cmd,stdout=log,stderr=log)
        try:
            for i in range(80):
                if proc.poll() is not None:raise RuntimeError(f"server exited {proc.returncode}")
                try:
                    if request(base).get("status")=="ok":break
                except OSError:pass
                time.sleep(.25)
            else:raise RuntimeError("readiness timeout")
            for i in [x for pair in zip(ids[:24],ids[24:]) for x in pair]:
                c=build_case(w,tr,test,ws,i,data["train"]);assert c["top3"]==by[i]["top3"]
                p=prompt(c,test[i][0],data["train"]);t=time.monotonic()
                result=request(base,{"prompt":p,"grammar":"root ::= [ABCD]","n_predict":2,"temperature":0,"seed":42,"cache_prompt":False})
                choice=result["content"].strip()
                row={"index":i,"gold":test[i][1],"options":c["options"],"examples":c["examples"],"choice":choice,"model":c["options"].get(choice,"oos"),"prompt_sha":sha256(p.encode()).hexdigest(),"timings":result.get("timings"),"tokens_evaluated":result.get("tokens_evaluated"),"tokens_predicted":result.get("tokens_predicted"),"wall_seconds":time.monotonic()-t}
                with (out/"model_rows.jsonl").open("a") as f:f.write(json.dumps(row)+"\n")
                print(i,row["gold"],row["model"],flush=True)
        finally:
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    meta={"started_at":start,"completed_at":stamp(),"calibration_sha":digest(cal/"calibration.json"),"dataset_sha":DATA_SHA,
          "model_sha":MODEL_SHA,"sklearn":sklearn.__version__,"calls":48,"pool":len(rows),"wall_power_w":None}
    (out/"meta.json").write_text(json.dumps(meta,indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("calibrate","test"));p.add_argument("--data",type=Path,required=True);p.add_argument("--cal",type=Path,required=True);p.add_argument("--prior",type=Path);p.add_argument("--server",type=Path);p.add_argument("--model",type=Path);p.add_argument("--out",type=Path);a=p.parse_args();d=dataset(a.data)
    if a.stage=="calibrate":calibrate(d,a.cal)
    else:evaluate(d,a.cal,a.prior,a.server,a.model,a.out)
