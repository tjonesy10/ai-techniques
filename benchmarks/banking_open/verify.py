"""Recount indexed predictions independently of learning implementation."""
import argparse,base64,csv,hashlib,json,random
from pathlib import Path
POLICIES=("always","score","centroid","combined")
def recount(raw,labels,allowed,gold,n):
    if len(raw)!=len(gold)*2:raise ValueError("row count")
    result={}
    for j,name in enumerate(POLICIES):
        k=a=u=0
        for i,label in enumerate(gold):
            p,mask=raw[2*i:2*i+2]
            if p>=len(labels) or labels[p] not in allowed or mask>7:raise ValueError("invalid prediction/mask")
            accepted=j==0 or bool(mask&(1<<(j-1)))
            if i<n and accepted:a+=1;k+=labels[p]==label
            if i>=n and not accepted:u+=1
        result[name]={"known_n":n,"known_accepted":a,"known_correct":k,"unknown_n":len(gold)-n,"unknown_rejected":u}
    return result
def verify(data,run):
    for name,h in (("test.csv","d12d6e3bc4c3103966ae786dc435913c0c563dfa328f5a3646d0e62cfeeb474d"),("categories.json","53261da888122daf2d120d925458631d9619e15d82e56052e7a42e535ce32b63")):
        if hashlib.sha256((data/name).read_bytes()).hexdigest()!=h:raise ValueError("source hash")
    labels=sorted(json.loads((data/"categories.json").read_text()))
    with (data/"test.csv").open(newline="") as f:gold=[r["category"] for r in csv.DictReader(f)]
    perm=labels[:];random.Random(42).shuffle(perm);groups=[set(perm[i::5]) for i in range(5)]
    report=json.loads((run/"report.json").read_text());totals={};nrows=0;controls=0
    for i,target in enumerate(groups):
        proxy=groups[(i+1)%5];allowed=set(labels)-proxy-target
        k=[x for x in gold if x in allowed];unknown=[x for x in gold if x in target]
        raw=base64.b64decode((run/f"predictions-{i}.b64").read_text().strip(),validate=True)
        counts=recount(raw,labels,allowed,k+unknown,len(k));nrows+=len(k)+len(unknown)
        if counts!=report["folds"][i]["metrics"]:raise ValueError("mismatch")
        for name,m in counts.items():
            t=totals.setdefault(name,{})
            for key,v in m.items():t[key]=t.get(key,0)+v
        if i==0:
            for bad in (raw[:-2],bytes([labels.index(next(iter(target))),raw[1]])+raw[2:],bytes([raw[0],8])+raw[2:]):
                try:recount(bad,labels,allowed,k+unknown,len(k))
                except ValueError:controls+=1
                else:raise AssertionError("negative accepted")
    assert totals==report["totals"]
    altered=json.loads(json.dumps(totals));altered["score"]["known_correct"]+=1
    assert altered!=report["totals"] and controls==3 and nrows==12320
    print(f"Recounted {nrows} rows, four policies and four negative controls.")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--run",type=Path,required=True);a=p.parse_args();verify(a.data,a.run)
