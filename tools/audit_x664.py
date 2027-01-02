"""Separate SciQ recount, not a second human reviewer."""
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
import pyarrow.parquet as pq

def audit(source,out):
    assert hashlib.sha256(source.read_bytes()).hexdigest()=="3a719356a29b127fc54ef3c7f51a034db4bd105d5717215e8c85d2aa58d60667"
    rows=pq.read_table(source).to_pylist()
    assert len(rows)==1000
    def tok(s):
        # independent boundary scan of Unicode alphanumeric segments
        return "".join(c if c.isalnum() else " " for c in unicodedata.normalize("NFKC",s).casefold()).split()
    manifests=json.loads((out/"manifest.json").read_text())
    score=json.loads((out/"score.json").read_text())
    assert len(manifests)==24
    bound={}
    seenq=set();seens=set();groups=[0,0]
    for j in range(0,24,2):
        a,b=manifests[j:j+2];i=a["row"];r=rows[i]
        assert i==b["row"] and a["order"]==[0,1,2,3] and b["order"]==[3,2,1,0]
        q,s=r["question"],r["support"]
        assert tuple(tok(q)) not in seenq and tuple(tok(s)) not in seens
        seenq.add(tuple(tok(q)));seens.add(tuple(tok(s)))
        opts=sorted((r[x] for x in ("correct_answer","distractor1","distractor2","distractor3")),key=lambda x:(" ".join(tok(x)),x))
        words=tok(s)
        hits=[]
        for k,o in enumerate(opts):
            t=tok(o)
            if any(words[p:p+len(t)]==t for p in range(len(words)-len(t)+1)):hits.append(k)
        assert a["literal"]==b["literal"]==hits
        groups[int(len(hits)==1)]+=1
        bound[i]=(opts.index(r["correct_answer"]),hits)
    assert groups==[6,6]
    lookup={m["id"]:m for m in manifests}
    summary={}
    for d in ("1","2"):
        pred={};raw=out/f"raw-{d}.tsv";proc=json.loads((out/f"process-{d}.json").read_text())
        assert proc["raw_sha256"]==hashlib.sha256(raw.read_bytes()).hexdigest()
        for line in raw.read_text().splitlines():
            if line.startswith("LOAD\t"):continue
            pid,n,native,label,cpu,wall,*z=line.split("\t")
            assert pid in lookup and pid not in pred
            values=list(map(float,z[:4]));maxima=[i for i,x in enumerate(values) if x==max(values)]
            k=ord(label)-ord("A");assert k in maxima
            pred[pid]=lookup[pid]["order"][k]
        expected={arm:{k:0 for k in ("correct","wrong","hold")} for arm in ("direct","route","literal")}
        for i,(target,hits) in bound.items():
            a,b=pred.get(f"{i}-0"),pred.get(f"{i}-1")
            direct=a if a==b else None
            literal=hits[0] if len(hits)==1 else None
            route=literal if literal is not None else direct
            for arm,c in (("direct",direct),("route",route),("literal",literal)):
                expected[arm]["hold" if c is None else "correct" if c==target else "wrong"]+=1
        assert len(pred)==score[d]["actual_forwards"]
        assert all(score[d][arm]==v for arm,v in expected.items())
        summary[d]={"actual_forwards":len(pred),**expected}
    return {"matches_scoring":True,"groups":groups,"recount":summary}

if __name__=="__main__":
    result=audit(Path(sys.argv[1]),Path(sys.argv[2]))
    (Path(sys.argv[2])/"audit.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
