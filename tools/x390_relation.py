"""Selective read-only relational query interpretation; no gold supplied to test predictor."""
import collections
import hashlib
import itertools
import json
import math
import random
import resource
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from x389_attribute import tokens, anchor, mask, choose

TOPOLOGY=("Find","Relate","FilterConcept","What")


def group(name):
    return int(hashlib.sha256(" ".join(tokens(name)).encode()).hexdigest(),16)%10


def target(r):
    p=r["program"]
    return (*p[1]["inputs"],p[2]["inputs"][0])


def key_words(key):
    return set(tokens(key[0]+" "+key[2]))


def ranked(scores):
    k=choose(scores)
    if k is None:
        return None,0.,0.
    best=scores[k]
    second=max((v for x,v in scores.items() if x!=k),default=0.)
    return k,best,best-second


def main(kbpath,trainpath,out):
    t=time.process_time()
    kb=json.loads(Path(kbpath).read_text())
    rows=json.loads(Path(trainpath).read_text())
    ents,concepts=kb["entities"],kb["concepts"]
    names=collections.defaultdict(list)
    for eid,e in ents.items():
        names[tuple(tokens(e["name"]))].append(eid)
    maxlen=max(map(len,names))
    # Do not reuse sampled X388 training rows, even though they were only used for topology.
    prev=set(random.Random(388).sample(range(len(rows)),12000))
    pools=[[],[],[]]
    for i,r in enumerate(rows):
        if i in prev or tuple(x["function"] for x in r["program"])!=TOPOLOGY:
            continue
        b=group(r["program"][0]["inputs"][0])
        pools[0 if b<6 else 1 if b<8 else 2].append(i)

    from functools import lru_cache
    @lru_cache(None)
    def ancestors(cid):
        seen=set(); stack=[cid]
        while stack:
            c=stack.pop()
            if c not in seen:
                seen.add(c)
                stack.extend(concepts.get(c,{}).get("instanceOf",[]))
        return frozenset(seen)

    @lru_cache(None)
    def candidates(eid):
        found=collections.defaultdict(list)
        for ix,edge in enumerate(ents[eid]["relations"]):
            obj=edge["object"]
            if obj not in ents: continue
            cs=set().union(*(ancestors(c) for c in ents[obj]["instanceOf"]))
            for cn in {concepts[c]["name"] for c in cs if c in concepts}:
                found[(edge["predicate"],edge["direction"],cn)].append((ix,obj))
        return {k:{"entity":eid,"key":list(k),"positions":[ix for ix,obj in v],
                    "objects":sorted({obj for ix,obj in v}),"answer":ents[v[0][1]]["name"]}
                for k,v in found.items() if len({ents[obj]["name"] for ix,obj in v})==1}

    def input_for(i):
        eid,q=anchor(rows[i]["question"],names,maxlen)
        return eid,q,candidates(eid) if eid is not None else {}
    common=time.process_time()-t
    t=time.process_time()
    examples=[]
    for i in pools[0]:
        r=rows[i]
        q=mask(r["question"],r["program"][0]["inputs"][0])
        if q:
            examples.append((q,target(r)))
    vec=TfidfVectorizer(analyzer="char_wb",ngram_range=(3,5),min_df=2,dtype=np.float32)
    x=vec.fit_transform([q for q,k in examples])
    keys=sorted(set(k for q,k in examples))
    fit=time.process_time()-t

    def predict(indices):
        timing=collections.Counter()
        recs=[]
        for i in indices:
            t=time.process_time()
            eid,q,local=input_for(i)
            timing["anchor"]+=time.process_time()-t
            t=time.process_time()
            qw=set(tokens(q or ""))-{"entity"}
            lex=ranked({k:len(qw&key_words(k))/math.sqrt(max(1,len(qw)*len(key_words(k)))) for k in local})[0]
            timing["lexical"]+=time.process_time()-t
            t=time.process_time()
            sims=(vec.transform([q or ""])@x.T).toarray().ravel()
            rel=collections.defaultdict(float); con=collections.defaultdict(float)
            for (_,k),v in zip(examples,sims):
                rel[k[:2]]=max(rel[k[:2]],float(v))
                con[k[2]]=max(con[k[2]],float(v))
            def score(k):
                return (rel[k[:2]]+con[k[2]])/2 if rel[k[:2]] and con[k[2]] else 0.
            global_key=ranked({k:score(k) for k in keys})[0]
            timing["global"]+=time.process_time()-t
            t=time.process_time()
            lk,conf,margin=ranked({k:score(k) for k in local})
            timing["local"]+=time.process_time()-t
            recs.append({"row":i,"anchor":eid,"lexical":local.get(lex),"global":local.get(global_key),
                         "local":local.get(lk),"confidence":conf,"margin":margin})
        return recs,timing

    cal,ct=predict(pools[1])
    t=time.process_time()
    def correct(p,i):
        r=rows[i]
        return bool(p and p["key"]==list(target(r)) and
                    tokens(ents[p["entity"]]["name"])==tokens(r["program"][0]["inputs"][0]) and
                    p["answer"]==r["answer"])
    def policy(r,params):
        conf,margin,agree,fallback=params
        p=r["local"]
        if p is not None and r["confidence"]>=conf and r["margin"]>=margin and (
            agree=="none" or (agree in ("global","lexical") and p==r[agree]) or (agree=="either" and (p==r["global"] or p==r["lexical"]))):
            return p
        return r["lexical"] if fallback else None
    def count(rs,fn):
        right=wrong=0
        for r in rs:
            p=fn(r)
            if p is not None:
                if correct(p,r["row"]): right+=1
                else: wrong+=1
        return right,wrong
    # All calibration candidate selection occurs before any test prediction.
    baseline=count(cal,lambda r:r["lexical"])
    choices=[]
    for par in itertools.product((0.,.3,.5,.7,.9), (0.,.025,.05,.1,.2), ("none","global","lexical","either"), (False,True)):
        a,b=count(cal,lambda r:policy(r,par))
        if b<=baseline[1]:
            choices.append((a,-b,par))
    # Always feasible: abstain when unconfident and no lexical fallback.
    best=max(choices,key=lambda p:(p[0],p[1],p[2])) if choices else (0,0,(2.,2.,"none",False))
    calibration_cpu=time.process_time()-t
    test,tt=predict(pools[2])
    t=time.process_time()
    for r in test: r["selective"]=policy(r,best[2])
    select_cpu=time.process_time()-t
    full=common+fit+tt["anchor"]+tt["global"]
    result={"split_counts":list(map(len,pools)),"train_examples":len(examples),"train_keys":len(keys),
            "calibration_lexical":baseline,"calibration_selected":[best[0],-best[1]],"selected_policy":best[2],
            "calibration_cpu":calibration_cpu+sum(ct.values()),"fit_cpu":fit,"common_cpu":common,
            "cpu":{"lexical":common+tt["anchor"]+tt["lexical"],"global":full,
                   "local":full+tt["local"],"selective":full+tt["local"]+tt["lexical"]+select_cpu+calibration_cpu+sum(ct.values())},
            "rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"receipts":test}
    Path(out).write_text(json.dumps(result,sort_keys=True))
    print({k:v for k,v in result.items() if k!="receipts"})


if __name__=="__main__":
    main(*sys.argv[1:])
