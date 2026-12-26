"""Independent X103 dataset and probability/metric verifier. Standard library only."""
import argparse
import copy
import csv
import gzip
import hashlib
import io
import json
import math
import zipfile
from pathlib import Path

SEEDS=(1030,1031,1032)
BUDGETS=(32,64,128,256)
ARMS=("prevalence","logistic","extra_trees","hist_gb","tabicl")


def req(ok,message):
    if not ok:raise ValueError(message)


def h(s):
    return hashlib.sha256(s.encode("utf-8")).digest()


def source(root,name):
    with zipfile.ZipFile(root/(name+".zip")) as z:
        raw=z.read("hour.csv" if name=="bike" else "winequality-red.csv").decode()
    rows=list(csv.reader(io.StringIO(raw),delimiter="," if name=="bike" else ";"))
    head=rows.pop(0);groups={};train=[];test=[];labels=[]
    for i,row in enumerate(rows):
        if name=="wine":
            feature=tuple(float(v) for v in row[:-1])
            canonical="["+",".join(json.dumps(x) for x in feature)+"]"
            test_row=int.from_bytes(h("X103-wine-group:"+canonical)[:4],"big")%5==0
            groups.setdefault(feature,set()).add(test_row)
            label=int(float(row[-1])>=6)
        else:
            record=dict(zip(head,row))
            req(record["yr"] in ["0","1"],"year")
            test_row=record["yr"]=="1"
            label=int(float(record["cnt"])>=200)
        (test if test_row else train).append(i);labels.append(label)
    req(all(len(s)==1 for s in groups.values()),"group crossing")
    test=sorted(test,key=lambda i:(h("X103-test:"+name+":"+str(i)),i))[:128]
    return labels,train,test


def metrics(y,p):
    req(len(y)==len(p) and all(isinstance(v,(int,float)) and math.isfinite(v) and 0<=v<=1 for v in p),"probability")
    pos=[v for v,t in zip(p,y) if t==1];neg=[v for v,t in zip(p,y) if t==0]
    req(bool(pos) and bool(neg),"test classes")
    auc=sum((1 if a>b else .5 if a==b else 0) for a in pos for b in neg)/(len(pos)*len(neg))
    clipped=[min(max(v,1e-15),1-1e-15) for v in p]
    ll=-sum(math.log(v) if t else math.log1p(-v) for t,v in zip(y,clipped))/len(y)
    brier=sum((v-t)**2 for v,t in zip(p,y))/len(y)
    pred=[int(v>=.5) for v in p]
    acc=sum(a==b for a,b in zip(y,pred))/len(y)
    bal=sum(sum(a==b==c for a,b in zip(y,pred))/y.count(c) for c in (0,1))/2
    return dict(auc=auc,logloss=ll,brier=brier,accuracy=acc,balanced_accuracy=bal)


def audit(rows,root):
    expected=[(name,seed,b,arm) for name in ("wine","bike") for seed in SEEDS for b in BUDGETS for arm in ARMS]
    req([(r["dataset"],r["seed"],r["budget"],r["arm"]) for r in rows]==expected,"row coverage")
    data={name:source(root,name) for name in ("wine","bike")}
    counts={}
    for row in rows:
        name,seed,b,arm=(row[k] for k in ("dataset","seed","budget","arm"))
        labels,train,test=data[name]
        order=sorted(train,key=lambda i:(h("X103-support:"+name+":"+str(seed)+":"+str(i)),i))
        req(row["support"]==order[:b] and row["test"]==test and not set(order[:b])&set(test),"split IDs")
        req(row["labels"]==[labels[i] for i in test],"label")
        req(row["support_bytes"]==b*(11+1)*8,"support payload")
        req(len(row["p"])==128,"probability length")
        m=metrics(row["labels"],row["p"])
        for k,v in m.items():req(abs(v-row["metrics"][k])<1e-10,"metric "+k)
        key=f"{name}/{seed}/{b}/{arm}"
        counts[key]=m
    return {"contexts":len(rows),"probabilities":sum(len(r["p"]) for r in rows),"metrics":counts}


def controls(rows,root):
    rejected=[]
    def check(name,mutate):
        r=copy.deepcopy(rows);mutate(r)
        try:audit(r,root)
        except ValueError:rejected.append(name)
        else:raise ValueError("accepted corruption "+name)
    check("test_id",lambda r:r[0]["test"].__setitem__(0,9999999))
    check("label",lambda r:r[0]["labels"].__setitem__(0,1-r[0]["labels"][0]))
    check("probability",lambda r:r[0]["p"].__setitem__(0,1.5))
    check("metric",lambda r:r[0]["metrics"].__setitem__("auc",99))
    check("missing_context",lambda r:r.pop())
    check("group_crossing",lambda r:r[0]["support"].__setitem__(0,r[0]["test"][0]))
    return rejected


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("receipt");p.add_argument("--assets",type=Path,required=True);p.add_argument("--out",required=True);a=p.parse_args()
    rows=json.loads(gzip.decompress(Path(a.receipt).read_bytes()))
    report=audit(rows,a.assets);report["controls_rejected"]=controls(rows,a.assets)
    Path(a.out).write_text(json.dumps(report,indent=2))
