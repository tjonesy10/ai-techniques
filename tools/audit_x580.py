"""Independent balanced-row reconstruction and receipt mutation checks."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import time
import unicodedata
import zipfile
from collections import Counter

def digest(x):return hashlib.sha256(x.encode()).hexdigest()

def recreate(path):
    with zipfile.ZipFile(path) as z:
        with z.open("cladder-v1-meta-models.json") as f:ms=json.load(f)
        with z.open("cladder-v1-q-balanced.json") as f:qs=json.load(f)
    # Separate join strategy and prompt normalizer.
    models={m["model_id"]:m["background"] for m in ms}
    if len(models)!=len(ms):raise ValueError("duplicate model")
    records=[]
    for q in qs:
        m=q["meta"]
        s="{}\n\n{}\n\n{}".format(models[m["model_id"]],q["given_info"],q["question"])
        n=re.sub(r"\s+"," ",unicodedata.normalize("NFKC",s).casefold()).strip()
        records.append(dict(id=q["question_id"],model=m["model_id"],story=m["story_id"],graph=m["graph_id"],query=m["query_type"],rung=m["rung"],prompt_sha256=digest(s),normalized_sha256=digest(n)))
    return records

def expected_cohort(records):
    hist=Counter(r["normalized_sha256"] for r in records)
    remaining={r["id"]:r for r in records if hist[r["normalized_sha256"]]==1}
    order=[]
    for split in ("qualification","reserved"):
        for rung in (1,2,3):
            for _ in range(4):
                pool=[r for r in remaining.values() if r["rung"]==rung]
                if not pool:break
                r=min(pool,key=lambda x:digest("X580|"+str(x["id"])))
                order.append(dict(r,split=split))
                remaining={i:v for i,v in remaining.items() if v["model"]!=r["model"] and v["story"]!=r["story"] and v["normalized_sha256"]!=r["normalized_sha256"]}
    return order

def audit(receipt,records):
    hasher=digest(json.dumps(records,sort_keys=True,separators=(",",":")))
    if receipt["balanced_prompt_inventory_sha256"]!=hasher:raise ValueError("inventory hash")
    b=receipt["inventory"]["balanced"]
    if b["rows"]!=len(records) or b["distinct_normalized"]!=len({r["normalized_sha256"] for r in records}):
        raise ValueError("inventory count")
    hist=Counter(r["normalized_sha256"] for r in records)
    if receipt["excluded_duplicate_prompt_rows"]!=sum(hist[r["normalized_sha256"]]>1 for r in records):raise ValueError("duplicates")
    cohort=receipt["cohort"]
    if cohort!=expected_cohort(records):raise ValueError("cohort identity/order")
    for field in ("id","model","story","normalized_sha256"):
        if len({r[field] for r in cohort})!=len(cohort):raise ValueError("group overlap")
    counts=Counter(f"{r['split']}-{r['rung']}" for r in cohort)
    quotas=all(counts[f"{s}-{r}"]==4 for s in ("qualification","reserved") for r in (1,2,3))
    return dict(counts),quotas

def mutants(receipt,records):
    altered=[]
    for k,new in (("balanced_prompt_inventory_sha256","0"*64),("excluded_duplicate_prompt_rows",-1)):
        v=copy.deepcopy(receipt);v[k]=new;altered.append(v)
    v=copy.deepcopy(receipt);v["cohort"].pop();altered.append(v)
    v=copy.deepcopy(receipt);v["cohort"][0]["prompt_sha256"]="0"*64;altered.append(v)
    v=copy.deepcopy(receipt);v["cohort"].append(v["cohort"][0]);altered.append(v)
    n=0
    for v in altered:
        try:audit(v,records)
        except ValueError:n+=1
    return n

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,required=True);p.add_argument("--receipt",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();start,cpu=time.perf_counter(),time.process_time()
    records=recreate(a.input);receipt=json.loads(a.receipt.read_text())
    counts,ok=audit(receipt,records);n=mutants(receipt,records)
    a.output.write_text(json.dumps({"rows":len(records),"quotas":counts,"mutants_rejected":n,"gates":[True,True,True,True,ok,n>=4],"cpu_s":time.process_time()-cpu,"wall_s":time.perf_counter()-start},indent=2)+"\n")
