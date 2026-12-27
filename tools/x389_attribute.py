"""Bounded read-only KQA Pro Find/QueryAttr diagnostic."""
from collections import defaultdict
import datetime
import json
import math
import random
import re
import resource
import sys
import time
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer


def tokens(s):
    return re.findall(r"\w+",s.casefold())


def query_attr(row):
    return [p["function"] for p in row["program"]]==["Find","QueryAttr"]


def canonical(value):
    typ,v=value["type"],value["value"]
    if typ in ("string","year"):
        return str(v)
    if typ=="date":
        return datetime.date(*map(int,v.split("/"))).isoformat()
    if typ=="quantity":
        n=int(v) if v-int(v)<1e-5 else v
        return str(n)+(f" {value['unit']}" if value["unit"]!="1" else "")
    raise ValueError(typ)


def anchor(question,names,max_len):
    q=tokens(question)
    for n in range(min(len(q),max_len),0,-1):
        hits=[(i,tuple(q[i:i+n]),eid) for i in range(len(q)-n+1) for eid in names.get(tuple(q[i:i+n]),[])]
        ids={h[2] for h in hits}
        if len(ids)>1:
            return None,None
        if hits:
            i,_,eid=hits[0]
            return eid," ".join(q[:i]+["ENTITY"]+q[i+n:])
    return None,None


def mask(question,name):
    q=tokens(question); nt=tokens(name)
    for i in range(len(q)-len(nt)+1):
        if q[i:i+len(nt)]==nt:
            return " ".join(q[:i]+["ENTITY"]+q[i+len(nt):])
    return None


def choose(scores):
    if not scores:
        return None
    m=max(scores.values())
    if m<=0:
        return None
    best=[k for k,v in scores.items() if abs(v-m)<1e-8]
    return best[0] if len(best)==1 else None


def main(kbfile,trainfile,valfile,out):
    t=time.process_time()
    entities=json.loads(Path(kbfile).read_text())["entities"]
    train=json.loads(Path(trainfile).read_text())
    val=json.loads(Path(valfile).read_text())
    previous=set(random.Random(1388).sample(range(len(val)),1000))
    heldout=[i for i,r in enumerate(val) if i not in previous and query_attr(r)]
    heldout_names={tuple(tokens(val[i]["program"][0]["inputs"][0])) for i in heldout}
    names=defaultdict(list)
    for eid,ent in entities.items():
        names[tuple(tokens(ent["name"]))].append(eid)
    max_len=max(map(len,names))
    fields={}
    for eid,ent in entities.items():
        attrs=defaultdict(list)
        for i,a in enumerate(ent["attributes"]):
            try:
                v=canonical(a["value"])
            except (ValueError,KeyError,OverflowError):
                continue
            attrs[a["key"]].append((i,v))
        fields[eid]={k:(v[0][1],[i for i,_ in v]) for k,v in attrs.items() if len({val for _,val in v})==1}
    inputs=[anchor(val[i]["question"],names,max_len) for i in heldout]
    common=time.process_time()-t
    def packet(eid,key):
        if eid is None or key not in fields[eid]:
            return None
        ans,ix=fields[eid][key]
        return {"entity":eid,"key":key,"answer":ans,"positions":ix}
    t=time.process_time()
    lexical=[]
    for eid,q in inputs:
        if eid is None:
            lexical.append(None);continue
        qw=set(tokens(q))-{"entity"}
        score={}
        for key in fields[eid]:
            kw=set(tokens(key))
            score[key]=len(qw&kw)/math.sqrt(max(1,len(kw)*len(qw)))
        lexical.append(packet(eid,choose(score)))
    lex_cpu=time.process_time()-t+common
    t=time.process_time()
    examples=[]
    for r in train:
        if not query_attr(r):
            continue
        name=r["program"][0]["inputs"][0]
        if tuple(tokens(name)) in heldout_names:
            continue
        q=mask(r["question"],name)
        if q:
            examples.append((q,r["program"][1]["inputs"][0]))
    vec=TfidfVectorizer(analyzer="char_wb",ngram_range=(3,5),min_df=2,dtype="float32")
    # Use explicit numpy dtype for sklearn's sparse API.
    import numpy as np
    vec.dtype=np.float32
    x=vec.fit_transform([q for q,k in examples])
    qmat=vec.transform([q or "" for _,q in inputs])
    by=defaultdict(list)
    for j,(_,key) in enumerate(examples):
        by[key].append(j)
    prep=time.process_time()-t+common
    t=time.process_time()
    global_out=[]
    for j,(eid,q) in enumerate(inputs):
        if eid is None:
            global_out.append(None);continue
        row=(qmat[j]@x.T).toarray().ravel()
        scores={key:float(row[idx].max()) for key,idx in by.items()}
        global_out.append(packet(eid,choose(scores)))
    global_cpu=time.process_time()-t+prep
    t=time.process_time()
    local=[]
    for j,(eid,q) in enumerate(inputs):
        if eid is None:
            local.append(None);continue
        idx=[i for key in fields[eid] for i in by.get(key,[])]
        vals=(qmat[j]@x[idx].T).toarray().ravel() if idx else []
        scores={}
        for i,v in zip(idx,vals):
            key=examples[i][1]
            scores[key]=max(scores.get(key,0),float(v))
        local.append(packet(eid,choose(scores)))
    local_cpu=time.process_time()-t+prep
    recs=[{"row":i,"anchor":inputs[j][0],"lexical":lexical[j],"global":global_out[j],"local":local[j]} for j,i in enumerate(heldout)]
    result={"rows":len(heldout),"train_examples":len(examples),"train_keys":len(by),"heldout_entities":len(heldout_names),"linked":sum(eid is not None for eid,q in inputs),"common_cpu":common,"fit_cpu":prep-common,"cpu":{"lexical":lex_cpu,"global":global_cpu,"local":local_cpu},"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"receipts":recs}
    Path(out).write_text(json.dumps(result,sort_keys=True))
    print({k:v for k,v in result.items() if k!="receipts"})


if __name__=="__main__":
    main(*sys.argv[1:])
