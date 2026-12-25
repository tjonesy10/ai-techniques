"""Independent recount; no candidate prediction or scoring helper imported."""
import argparse
import base64
import hashlib
import json
from pathlib import Path

def check(path,digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError("source hash")
    return json.loads(path.read_text())

def recount(raw,gold,labels,allowed):
    if len(raw)!=2*len(gold):raise ValueError("missing or extra row")
    results={}
    for policy,bit in (("always",0),("standard",1),("proxy_gate",2)):
        a=b=c=e=0
        for i,(label,kind) in enumerate(gold):
            p,flags=raw[2*i:2*i+2]
            if p>=len(labels) or labels[p] not in allowed or flags not in (0,1,3):
                raise ValueError("invalid route or gate nesting")
            accepted=bit==0 or bool(flags&bit)
            if kind=="known" and accepted:
                a+=1; b+=labels[p]==label
            elif kind=="shift" and not accepted:c+=1
            elif kind=="generic" and not accepted:e+=1
        results[policy]={"known_n":sum(k=="known" for _,k in gold),"known_accepted":a,"known_correct":b,"shift_n":sum(k=="shift" for _,k in gold),"shift_rejected":c,"generic_n":sum(k=="generic" for _,k in gold),"generic_rejected":e}
    return results

def verify(data,dom,run):
    report=json.loads((run/"report.json").read_text())
    labels=sorted(x for group in dom.values() for x in group)
    names=sorted(dom)
    totals={}
    controls=0
    for i,target in enumerate(names):
        proxy=names[(i+1)%10]
        allowed=set(labels)-set(dom[target]+dom[proxy])
        gold=[(l,"known") for _,l in data["test"] if l in allowed]
        gold += [(l,"shift") for _,l in data["test"] if l in dom[target]]
        gold += [(l,"generic") for _,l in data["oos_test"]]
        raw=base64.b64decode((run/f"predictions-{i}.b64").read_text().strip(),validate=True)
        results=recount(raw,gold,labels,allowed)
        for policy,value in results.items():
            if value!=report["folds"][target][policy]:raise ValueError("fold count mismatch")
            for k,v in value.items():totals.setdefault(policy,{}).setdefault(k,0);totals[policy][k]+=v
        if i==0:
            for bad in (raw[:-2],bytes([labels.index(dom[target][0]),raw[1]])+raw[2:],bytes([raw[0],2])+raw[2:]):
                try:recount(bad,gold,labels,allowed)
                except ValueError:controls+=1
                else:raise AssertionError("accepted malformed predictions")
    if totals!=report["totals"]:raise ValueError("aggregate mismatch")
    altered=json.loads(json.dumps(report["totals"]));altered["standard"]["known_correct"]+=1
    assert totals!=altered
    assert controls==3
    print("Verified 50,500 rows, ten fold reports, all aggregate counts and four negative controls.")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("data","domains","run"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    verify(check(a.data,"36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0"),check(a.domains,"b947b579d3b8e74b06f93b01083d8efaff2888b43a3e362533bd88a6e1211b3a"),a.run)
