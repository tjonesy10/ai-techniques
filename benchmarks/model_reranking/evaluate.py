"""CLINC rejected-input review-only reranking by pinned tiny language model."""
import argparse
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import random
import socket
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from benchmarks.clinc.evaluate import create,dataset,DATA_SHA
from benchmarks.model_memory.evaluate import request,MODEL_SHA
import numpy as np
import sklearn

THRESHOLD=0.15279597322712674  # previously frozen X18 word-only score threshold
N=24
SEED=3701

def select(scores):
    """Stratified random sample by source split, not by gold label correctness."""
    result=[]
    for a,b in ((0,4500),(4500,5500)):
        eligible=[i for i in range(a,b) if scores[i]<THRESHOLD]
        random.Random(SEED+a).shuffle(eligible)
        if len(eligible)<N:raise ValueError("not enough rejected rows")
        result+=eligible[:N]
    return result

def fit(data):
    m=create("word")
    texts,labels=zip(*data["train"])
    m.fit(list(texts),list(labels))
    f=m.named_steps["features"]
    train=f.transform(texts)
    test=data["test"]+data["oos_test"]
    scores=m.decision_function([r[0] for r in test])
    return m,train,test,scores

def build_case(m,train,test,scores,index,trainrows):
    ordered=np.argsort(-scores[index],kind="stable")[:3]
    labels=[str(m.classes_[i]) for i in ordered]
    text,gold=test[index]
    x=m.named_steps["features"].transform([text])
    similarities=(train@x.T).toarray().ravel()
    examples={};best={}
    for label in labels:
        candidates=[i for i,r in enumerate(trainrows) if r[1]==label]
        selected=sorted(candidates,key=lambda j:(-similarities[j],j))[:2]
        examples[label]=selected
        best[label]=float(similarities[selected[0]])
    nearest=max(labels,key=lambda label:best[label])
    choices=labels+["oos"]
    random.Random(SEED+index).shuffle(choices)
    opts=dict(zip("ABCD",choices))
    return {"index":index,"gold":gold,"svm":labels[0],"nearest":nearest,"top3":labels,
            "max_score":float(scores[index,ordered[0]]),"similarities":best,"examples":examples,"options":opts}

def prompt(c,text,trainrows):
    lines=[]
    for letter,label in c["options"].items():
        if label=="oos":lines.append(f"{letter}: none of these intents")
        else:
            examples=" | ".join(trainrows[i][0] for i in c["examples"][label])
            lines.append(f"{letter}: {label.replace('_',' ')}. Examples: {examples}")
    body=("Choose the single option that best matches the user's actual intent. "
          "If none of the intents matches, choose none of these intents. Choose only the option letter.\n"
          "User request: "+text+"\n"+"\n".join(lines)+"\nAnswer letter:")
    return "<|im_start|>system\nYou classify user requests by intent.<|im_end|>\n<|im_start|>user\n"+body+"<|im_end|>\n<|im_start|>assistant\n"

def main(data_path,server,model,out):
    if sha256(model.read_bytes()).hexdigest()!=MODEL_SHA:raise ValueError("model hash mismatch")
    start=datetime.now(timezone.utc).isoformat()
    data=dataset(data_path);m,train,test,scores=fit(data)
    maximum=scores.max(axis=1);indices=select(maximum)
    out.mkdir(parents=True,exist_ok=False)
    # Full reject mask only; labels and raw utterances remain in original public source.
    (out/"selection.json").write_text(json.dumps({"rejected_indices":[int(i) for i in np.flatnonzero(maximum<THRESHOLD)],
      "sample":indices,"threshold":THRESHOLD,"seed":SEED},indent=2)+"\n")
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
            else:raise RuntimeError("server readiness timeout")
            # Alternate known and OOS calls to avoid confounding time with stratum.
            for index in [x for pair in zip(indices[:N],indices[N:]) for x in pair]:
                c=build_case(m,train,test,scores,index,data["train"])
                p=prompt(c,test[index][0],data["train"])
                t=time.monotonic()
                response=request(base,{"prompt":p,"grammar":"root ::= [ABCD]","n_predict":2,"temperature":0,"seed":42,"cache_prompt":False})
                raw=response["content"].strip();choice=c["options"].get(raw,"oos")
                c.update({"choice":raw,"model":choice,"consensus":choice if choice==c["svm"] else "oos",
                          "wall_seconds":time.monotonic()-t,"tokens_evaluated":response.get("tokens_evaluated"),
                          "tokens_predicted":response.get("tokens_predicted"),"timings":response.get("timings"),
                          "prompt_sha256":sha256(p.encode()).hexdigest()})
                with (out/"cases.jsonl").open("a") as f:f.write(json.dumps(c,sort_keys=True)+"\n")
                print(index,c["gold"],c["svm"],choice,flush=True)
        finally:
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    files=["benchmarks/model_reranking/evaluate.py","benchmarks/model_reranking/verify.py","benchmarks/clinc/evaluate.py"]
    meta={"started_at":start,"completed_at":datetime.now(timezone.utc).isoformat(),"dataset_sha256":DATA_SHA,
          "model_sha256":MODEL_SHA,"runtime":"llama.cpp b13708 CPU four threads, seed 42, temperature 0",
          "environment":{"python":platform.python_version(),"sklearn":sklearn.__version__},
          "hashes":{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files},
          "calls":2*N,"wall_power_w":None,"total_energy_j":None}
    (out/"meta.json").write_text(json.dumps(meta,indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--server",type=Path,required=True);p.add_argument("--model",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();main(a.data,a.server.resolve(),a.model.resolve(),a.out)
