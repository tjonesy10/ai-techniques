"""Independent split, threshold, route, and count verifier; no evaluator imports."""
import base64,gzip,hashlib,json,sys
from pathlib import Path
import pyarrow.parquet as pq

def decode(path, digest):
    raw=gzip.decompress(base64.b64decode(Path(path).read_bytes()))
    assert hashlib.sha256(raw).hexdigest()==digest
    return [json.loads(s) for s in raw.splitlines()]
def hashkey(prefix,i):return hashlib.sha256((prefix+str(i)).encode()).hexdigest()
def source(path):
    return pq.read_table(path).to_pylist()
def norm(s):return " ".join(s.lower().casefold().split())
def split(rows):
    texts=set();train=[];dev=[]
    by_class=[[] for _ in range(4)]
    for j,row in enumerate(rows):by_class[row["label"]].append(j)
    for ids in by_class:
        used=0
        for i in sorted(ids,key=lambda i:hashkey("53:",i)):
            text=" ".join(rows[i]["text"].casefold().split())
            if text in texts:continue
            texts.add(text)
            (train if used<4000 else dev).append(i)
            used+=1
            if used==4500:break
        assert used==4500
    return train,dev,texts
def ids_hash(ids):return hashlib.sha256(json.dumps(ids,separators=(",",":")).encode()).hexdigest()
def validate(rows,gold_ids,source_rows,threshold,metrics):
    assert [r[0] for r in rows]==gold_ids
    count=sum(r[4]<threshold for r in rows)
    random_ids=set(sorted(gold_ids,key=lambda i:hashkey("random53:",i))[:count])
    c={k:[0]*4 for k in ("cheap","rich","cascade","random")}
    for i,g,p,q,m,esc,ran in rows:
        assert source_rows[i]["label"]==g and 0<=p<4 and 0<=q<4
        assert esc==(m<threshold) and ran==(i in random_ids)
        for name,pred in (("cheap",p),("rich",q),("cascade",q if esc else p),("random",q if ran else p)):
            c[name][g]+=int(pred==g)
    assert count==metrics["rich_calls"]
    for k,counts in c.items():
        assert sum(counts)==metrics["policies"][k]["correct"] and counts==metrics["policies"][k]["correct_by_class"]
        assert metrics["policies"][k]["rich_calls"]==(0 if k=="cheap" else len(rows) if k=="rich" else count)
def main():
    train=source(sys.argv[1]);out=Path(sys.argv[2]);frozen=json.loads((out/"frozen.json").read_text())
    assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()==frozen["source_train_sha"]
    tr,dv,seen=split(train);assert ids_hash(tr)==frozen["train_id_sha"] and ids_hash(dv)==frozen["dev_id_sha"]
    val=decode(out/"dev.jsonl.gz.b64",frozen["dev_receipts_sha"]);assert [r[0] for r in val]==dv
    assert all(train[i]["label"]==g for i,g,_,_,_ in val)
    rich=sum(g==r for _,g,_,r,_ in val);assert rich==frozen["rich_correct"]
    grid=[]
    for t in [0,.05,.1,.2,.3,.4,.5,.75,1,1.5,2,3,10]:
        grid.append([t,sum(m>=t for _,_,_,_,m in val),sum(g==(p if m>=t else r) for _,g,p,r,m in val)])
    assert grid==frozen["grid"]
    valid=[(n,-t) for t,n,c in grid if c>=rich-.005*len(val)]
    assert frozen["threshold"]==(-max(valid)[1] if valid else 1e99)
    secondary=min(grid,key=lambda row:(abs(row[1]-len(val)/2),row[0]))[0]
    assert secondary==frozen["secondary_threshold"]
    threshold=secondary if "--secondary" in sys.argv else frozen["threshold"]
    print("validation receipts",len(val),"threshold",threshold)
    if len(sys.argv)<4:return
    src=source(sys.argv[3]);report=json.loads((out/"metrics.json").read_text());assert hashlib.sha256(Path(sys.argv[3]).read_bytes()).hexdigest()==report["test_sha"]
    ids=[i for i,r in enumerate(src) if " ".join(r["text"].casefold().split()) not in seen]
    assert report["excluded_ids"]==sorted(set(range(len(src)))-set(ids))
    total=0;reject=0
    for mix,metrics in report["mixes"].items():
        rows=decode(out/f"{mix}.jsonl.gz.b64",metrics["receipt_sha"])
        validate(rows,ids,src,threshold,metrics);total+=len(rows)
        for j,change in ((0,-1),(1,(rows[0][1]+1)%4),(5,not rows[0][5]),(6,not rows[0][6])):
            bad=[list(r) for r in rows];bad[0][j]=change
            try:validate(bad,ids,src,threshold,metrics)
            except AssertionError:reject+=1
            else:raise RuntimeError("corrupt receipt accepted")
    print(json.dumps({"verified":total,"dev_verified":len(val),"corruptions_rejected":reject}))
if __name__=="__main__":main()
