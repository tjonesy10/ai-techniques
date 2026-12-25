"""Independent receipt and source-split audit."""
import argparse,base64,gzip,hashlib,json,math
from collections import defaultdict
from pathlib import Path
import pyarrow.parquet as pq
def H(s):return hashlib.sha256(s.encode()).digest()
def norm(s):return " ".join(s.casefold().split())
def read(p):
    raw=gzip.decompress(base64.b64decode(p.read_bytes()));return [json.loads(l) for l in raw.splitlines()],hashlib.sha256(raw).hexdigest()
def dataset(p):
    tab=pq.read_table(p);return tab["premise"].to_pylist(),tab["hypothesis"].to_pylist(),tab["label"].to_pylist()
def pick(data,split,limit,blocked):
    p,h,y=data;seen=set();result=[]
    for c in range(3):
        count=0
        for i in sorted([j for j,label in enumerate(y) if label==c],key=lambda j:H("55:"+split+":"+str(j))):
            key=(norm(p[i]),norm(h[i]))
            if key in seen or key[0] in blocked:continue
            seen.add(key);result.append(i);count+=1
            if count==limit:break
        assert count==limit
    return result,{norm(p[i]) for i in result}
def exp_test(data,blocked):
    p,h,y=data;seen=set();ids=[];ex={"unknown":0,"prior_premise":0,"duplicate":0}
    for i,label in enumerate(y):
        k=(norm(p[i]),norm(h[i]))
        if label not in (0,1,2):ex["unknown"]+=1
        elif k[0] in blocked:ex["prior_premise"]+=1
        elif k in seen:ex["duplicate"]+=1
        else:ids.append(i);seen.add(k)
    return ids,ex
def audit(rows,ids,data,report):
    p,h,y=data;names=report["routes"];n=len(ids)
    assert sorted(names)==sorted(["hyp","cheap","rich","margin-25","random-25","margin-50","random-50"])
    assert report["n"]==n==len(rows) and report["labels"]==[sum(y[i]==c for i in ids) for c in range(3)]
    group=defaultdict(list)
    for j,(i,g,hp,c,r,m,flags) in enumerate(rows):
        assert i==ids[j] and g==y[i] and all(a in (0,1,2) for a in (hp,c,r)) and math.isfinite(m) and m>=0 and 0<=flags<128
        group[norm(h[i])].append(j)
    contrast=[a for a in group.values() if len({rows[j][1] for j in a})>1]
    assert report["contrast_groups"]==len(contrast) and report["contrast_rows"]==sum(map(len,contrast))
    for idx,k in enumerate(names):
        if k in ("hyp","cheap"):expected=set()
        elif k=="rich":expected=set(ids)
        else:
            base,pct=k.split("-")
            def rank(row):return (row[5],row[0]) if base=="margin" else H("55:random:"+str(row[0]))
            expected={r[0] for r in sorted(rows,key=rank)[:n*int(pct)//100]}
        correct=[];by=[0]*3;helpful=harmful=0
        actual={r[0] for r in rows if r[-1]&(1<<idx)};assert actual==expected
        for i,g,hp,c,r,m,flags in rows:
            use=i in actual;ans=hp if k=="hyp" else r if use else c
            ok=ans==g;correct.append(ok);by[g]+=ok
            helpful+=use and r==g and c!=g;harmful+=use and r!=g and c==g
        s=report["stats"][k]
        assert (sum(correct),by,len(actual),helpful,harmful)==(s["correct"],s["by_class"],s["rich_calls"],s["helpful"],s["harmful"])
        assert sum(all(correct[j] for j in a) for a in contrast)==s["contrast_all_correct"]
        assert sum(correct[j] for a in contrast for j in a)==s["contrast_correct"]
        assert len(s["seconds"])==3 and all(math.isfinite(t) and t>0 for t in s["seconds"]) and sorted(s["seconds"])[1]==s["median_seconds"]
def main(src,out):
    import copy
    f=json.loads((out/"frozen.json").read_text());r=json.loads((out/"report.json").read_text())
    for name,expected in [("train",f["train_sha"]),("validation",f["validation_sha"]),("test",r["test_sha"])]:
        assert hashlib.sha256((src/f"{name}.parquet").read_bytes()).hexdigest()==expected
    tr=dataset(src/"train.parquet");dv=dataset(src/"validation.parquet");te=dataset(src/"test.parquet")
    ti,a=pick(tr,"train",8000,set());di,b=pick(dv,"validation",1000,a)
    for ids,k in [(ti,"train_ids_sha"),(di,"validation_ids_sha")]:assert hashlib.sha256(json.dumps(ids,separators=(",",":")).encode()).hexdigest()==f[k]
    dev,ds=read(out/"dev.b64");assert ds==f["dev_receipt_sha"] and len(dev)==len(di)==3000
    for j,row in enumerate(dev):assert row[0]==di[j] and row[1]==dv[2][di[j]]
    for idx,k in enumerate(("hyp","cheap","rich"),2):assert sum(row[idx]==row[1] for row in dev)==f["fit"][k]["dev_correct"]
    ids,ex=exp_test(te,a|b);assert r["excluded"]==ex
    rows,ts=read(out/"test.b64");assert ts==r["receipt_sha"]
    audit(rows,ids,te,r)
    rejected=0
    for mutation in ("label","row_id","route","budget_total","contrast","margin"):
        bad=copy.deepcopy(rows);rr=copy.deepcopy(r)
        if mutation=="label":bad[0][1]=(bad[0][1]+1)%3
        if mutation=="row_id":bad[0][0]=bad[1][0]
        if mutation=="route":bad[0][-1]^=1<<r["routes"].index("margin-25")
        if mutation=="budget_total":rr["stats"]["random-50"]["rich_calls"]+=1
        if mutation=="contrast":rr["stats"]["hyp"]["contrast_all_correct"]+=1
        if mutation=="margin":bad[0][5]=-1
        try:audit(bad,ids,te,rr)
        except AssertionError:rejected+=1
        else:raise RuntimeError("accepted "+mutation)
    print(json.dumps({"rows":len(rows),"dev":len(dev),"policy_decisions":len(rows)*7,"controls_rejected":rejected,"method":"independent source split, labels, route ranking, budget, contrasts and aggregates; evaluator checked actual partial prediction parity"}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("src",type=Path);p.add_argument("out",type=Path);a=p.parse_args();main(a.src,a.out)
