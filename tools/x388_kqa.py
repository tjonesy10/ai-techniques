"""KQA Pro operation/dependency skeletons, without argument values or execution."""
from collections import Counter
import json
import math
import random
import resource
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import Ridge
from sklearn.preprocessing import normalize


def encode(program):
    return [json.dumps([p["function"],len(p["inputs"]),[i-j for j in p["dependencies"]]],separators=(",",":")) for i,p in enumerate(program)]


def sample(n,k,seed):
    return sorted(random.Random(seed).sample(range(n),k))


def complete(seq, deps):
    if not seq:
        return False
    todo=[len(seq)-1]
    reached=set()
    while todo:
        i=todo.pop()
        if i not in reached:
            reached.add(i)
            todo.extend(i-d for d in deps[seq[i]])
    return len(reached)==len(seq)


def decode(bag, vocab, bigram, prev_counts, deps, constrained):
    n=sum(bag.values())
    if n<1 or n>16:
        return None
    states=[(0.0,(),bag)]
    for i in range(n):
        candidates=[]
        for score,seq,remaining in states:
            for token,count in remaining.items():
                if count<=0 or (constrained and any(d>i for d in deps[token])):
                    continue
                prev=seq[-1] if seq else "@start"
                new=seq+(token,)
                if constrained and i==n-1 and not complete(new,deps):
                    continue
                value=math.log((bigram[prev,token]+1)/(prev_counts[prev]+len(vocab)+1))
                if i==n-1:
                    value+=math.log((bigram[token,"@end"]+1)/(prev_counts[token]+len(vocab)+1))
                counts=remaining.copy()
                counts[token]-=1
                candidates.append((score+value,new,counts))
        if not candidates:
            return None
        candidates.sort(key=lambda s:(-s[0],s[1]))
        states=candidates[:32 if constrained else 1]
    return list(states[0][1])


def main(trainpath,testpath,out):
    t=time.process_time()
    train=json.loads(Path(trainpath).read_text())
    test=json.loads(Path(testpath).read_text())
    train_idx=sample(len(train),12000,388)
    test_idx=sample(len(test),1000,1388)
    qs=[train[i]["question"] for i in train_idx]
    seen=set(qs)
    eligible=[i for i in test_idx if test[i]["question"] not in seen]
    programs=[encode(train[i]["program"]) for i in train_idx]
    vocab=sorted({v for p in programs for v in p})
    cols={v:i for i,v in enumerate(vocab)}
    deps={v:json.loads(v)[2] for v in vocab}
    y=np.zeros((len(programs),len(vocab)),dtype=np.float32)
    for i,program in enumerate(programs):
        for v,n in Counter(program).items():
            y[i,cols[v]]=n
    vec=CountVectorizer(ngram_range=(1,3),token_pattern=r"(?u)\b\w+\b|[^\w\s]",min_df=2,dtype=np.float32)
    x=vec.fit_transform(qs)
    q=vec.transform([test[i]["question"] for i in eligible])
    common=time.process_time()-t
    t=time.process_time()
    xn,qn=normalize(x),normalize(q)
    nearest=[]
    for j in range(0,len(eligible),64):
        nearest.extend((qn[j:j+64]@xn.T).toarray().argmax(axis=1).tolist())
    near_cpu=time.process_time()-t+common
    t=time.process_time()
    model=Ridge(alpha=10.0,solver="lsqr",tol=.001,max_iter=300).fit(x,y)
    predictions=np.maximum(0,np.rint(model.predict(q))).astype(int)
    bigram=Counter()
    prev=Counter()
    for seq in programs:
        chain=["@start",*seq,"@end"]
        for a,b in zip(chain,chain[1:]):
            bigram[a,b]+=1
            prev[a]+=1
    bags=[Counter({v:int(n) for v,n in zip(vocab,pred) if n}) for pred in predictions]
    fact_cpu=time.process_time()-t+common
    t=time.process_time()
    greedy=[decode(bag,vocab,bigram,prev,deps,False) for bag in bags]
    greedy_cpu=time.process_time()-t+fact_cpu
    t=time.process_time()
    beam=[decode(bag,vocab,bigram,prev,deps,True) for bag in bags]
    beam_cpu=time.process_time()-t+fact_cpu
    rows=[{"row":i,"neighbor":train_idx[nearest[j]],"nearest":programs[nearest[j]],"predicted_bag":bags[j],"greedy":greedy[j],"beam":beam[j]} for j,i in enumerate(eligible)]
    result={"train_count":len(train_idx),"test_count":len(test_idx),"eligible":len(eligible),"excluded":sorted(set(test_idx)-set(eligible)),
            "vocab":len(vocab),"features":x.shape[1],"common_cpu":common,"factor_cpu":fact_cpu,
            "cpu":{"nearest":near_cpu,"greedy":greedy_cpu,"beam":beam_cpu},"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "ridge_bytes":model.coef_.nbytes+model.intercept_.nbytes,"nearest_sparse_bytes":xn.data.nbytes+xn.indices.nbytes+xn.indptr.nbytes,"receipts":rows}
    Path(out).write_text(json.dumps(result,sort_keys=True))
    print({k:v for k,v in result.items() if k!="receipts"})


if __name__=="__main__":
    main(*sys.argv[1:])
