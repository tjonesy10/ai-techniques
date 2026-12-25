"""Independent receipt audit: reconstruct source rows, rankings and aggregates."""
import argparse, base64, bisect, gzip, hashlib, json, math
from pathlib import Path
import pyarrow.parquet as pq
from collections import Counter
def H(s):return hashlib.sha256(s.encode()).digest()
def norm(t):return " ".join(t.casefold().split())
def records(path):
    raw=gzip.decompress(base64.b64decode(path.read_bytes()))
    return [json.loads(s) for s in raw.splitlines()],hashlib.sha256(raw).hexdigest()
def source_ids(path):
    tab=pq.read_table(path);texts=tab["text"].to_pylist();ys=tab["label"].to_pylist()
    seen=set();dev=[];evaluation=[]
    classes=[[i for i,y in enumerate(ys) if y==c] for c in range(4)]
    for ids in classes:
        accepted=0
        for i in sorted(ids,key=lambda i:H("53:"+str(i))):
            n=norm(texts[i])
            if n in seen:continue
            seen.add(n);accepted+=1
            if accepted>4000:dev.append(i)
            if accepted==4500:break
        assert accepted==4500
    for ids in classes:
        accepted=0
        for i in sorted(ids,key=lambda i:H("54:"+str(i))):
            n=norm(texts[i])
            if n in seen:continue
            seen.add(n);evaluation.append(i);accepted+=1
            if accepted==2048:break
        assert accepted==2048
    return dev,sorted(evaluation,key=lambda i:H("54:batch:"+str(i))),ys
def verify_table(table,dev):
    cuts=(.25,.5,1,1.5,2,3);assert tuple(table["cuts"])==cuts
    n=Counter();gain=Counter()
    for _,y,c,r,m in dev:
        ix=(bisect.bisect_right(cuts,m),c);n[ix]+=1;gain[ix]+=(r==y)-(c==y)
    g=sum(gain.values())/len(dev);assert table["global"]==g
    for b in range(7):
        count=sum(n[b,c] for c in range(4));wins=sum(gain[b,c] for c in range(4))
        pooled=(wins+20*g)/(count+20)
        assert math.isclose(pooled,table["bins"][b],abs_tol=1e-15)
        for c in range(4):
            assert table["counts"][b][c]==n[b,c] and table["gains"][b][c]==gain[b,c]
            assert math.isclose((gain[b,c]+20*pooled)/(n[b,c]+20),table["classbin"][b][c],abs_tol=1e-15)
def audit(rows,ids,ys,table,report):
    names=report["routes"];assert len(rows)==len(ids)==8192
    assert sorted(names)==sorted(["cheap","rich"]+[f"{p}-{b}" for b in (64,128) for p in ("random","margin","bin","classbin","oracle")])
    for j,(i,g,c,r,m,flags) in enumerate(rows):
        assert i==ids[j] and g==ys[i] and c in range(4) and r in range(4) and math.isfinite(m) and m>=0 and 0<=flags<2**len(names)
    for k,name in enumerate(names):
        count=helpful=harmful=total=0;by=[0]*4;worst=256
        for a in range(0,len(rows),256):
            block=rows[a:a+256]
            if name in ("cheap","rich"):expected=set(r[0] for r in block) if name=="rich" else set()
            else:
                pol,budget=name.split("-");budget=int(budget)
                def order(row):
                    i,g,c,r,m,_=row;bi=bisect.bisect_right(table["cuts"],m)
                    if pol=="random":return H("54:random:"+str(i))
                    if pol=="margin":return (m,i)
                    if pol=="oracle":return ((c==g)-(r==g),i)
                    s=table["bins"][bi] if pol=="bin" else table["classbin"][bi][c]
                    return (-s,m,i)
                expected={r[0] for r in sorted(block,key=order)[:budget]}
            observed={r[0] for r in block if r[-1]&(1<<k)}
            assert observed==expected
            batch=0
            for i,g,c,r,m,_ in block:
                use=i in observed;count+=use
                helpful+=use and c!=g and r==g;harmful+=use and c==g and r!=g
                ok=(r if use else c)==g;batch+=ok;by[g]+=ok
            total+=batch;worst=min(worst,batch)
        q=report["stats"][name]
        assert (q["correct"],q["by_class"],q["worst_batch_correct"],q["rich_calls"],q["helpful"],q["harmful"])==(total,by,worst,count,helpful,harmful)
def main(source,out):
    import copy
    table=json.loads((out/"allocator.json").read_text());report=json.loads((out/"report.json").read_text())
    assert hashlib.sha256(source.read_bytes()).hexdigest()==report["source_sha"]
    assert hashlib.sha256((out/"allocator.json").read_bytes()).hexdigest()==report["allocator_sha"]
    dev_ids,ids,ys=source_ids(source);dev,dh=records(out/"dev.jsonl.gz.b64")
    assert dh==table["dev_sha"] and [r[0] for r in dev]==dev_ids and all(r[1]==ys[r[0]] for r in dev)
    verify_table(table,dev)
    controls=0
    for mix in ("clean","typo"):
        rows,sha=records(out/f"{mix}.jsonl.gz.b64");q=report["mix"][mix];assert sha==q["receipt_sha"]
        audit(rows,ids,ys,table,q)
        for mutation in ("label","route","total"):
            bad=copy.deepcopy(rows);qr=copy.deepcopy(q)
            if mutation=="label":bad[0][1]=(bad[0][1]+1)%4
            if mutation=="route":bad[0][-1]^=1<<q["routes"].index("margin-64")
            if mutation=="total":qr["stats"]["rich"]["correct"]+=1
            try:audit(bad,ids,ys,table,qr)
            except AssertionError:controls+=1
            else:raise RuntimeError("accepted corrupt "+mutation)
    bad=copy.deepcopy(table);bad["classbin"][0][0]+=.1
    try:verify_table(bad,dev)
    except AssertionError:controls+=1
    else:raise RuntimeError("accepted corrupt table")
    assert controls==7
    print(json.dumps({"source_rows":len(ys),"dev_rows":len(dev),"test_receipts":2*len(ids),"policy_decisions":2*len(ids)*12,"corruption_controls_rejected":controls,"verification":"independent source split, table re-derive, budget, route and aggregate matching; model prediction parity checked in evaluator"}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("out",type=Path);a=p.parse_args();main(a.source,a.out)
