"""Independent Python query evaluation on the pinned source and fixture worlds."""
import math
import json
import sys
from collections import Counter
from tools.x420_counterfactual import source,worlds
from benchmarks.wikisql.model import canonical,sha

def evaluate(x,rows,plan):
    c,a,w=plan
    where=x["candidates"][w]
    values=[row[c] for row in rows if where is None or row[where[0]]==where[1]]
    if a==0:return values
    if a==3:return [len(values)]
    if not values:return [None]
    if a==1:return [max(values)]
    if a==2:return [min(values)]
    total=0.
    for v in values:total+=v
    return [total if a==4 else total/len(values)]

def digest(values):
    return sha(sorted([round(float(v),9) if isinstance(v,(float,int)) else v for v in values],key=canonical))

def equal(a,b):
    if len(a)!=len(b):return False
    if not a:return True
    if all(isinstance(v,(float,int)) for v in a+b):
        return all(abs(x-y)<=max(1e-9,1e-9*max(abs(x),abs(y))) for x,y in zip(sorted(a),sorted(b)))
    return Counter(a)==Counter(b)

def oracle(xs,rs):
    for x,r in zip(xs,rs):
        g,c=x["gold"],r["receipts"]["learned"]["query"]
        v=[]
        for j,world in enumerate(worlds(x)):
            ga,ca=evaluate(x,world,g),evaluate(x,world,c)
            if j==0:
                assert digest(ga)==r["gold_answer"] and digest(ca)==r["receipts"]["learned"]["answer_hash"],x["idx"]
                v.append(digest(ga)==digest(ca))
            else:v.append(equal(ga,ca))
        yield dict(idx=r["idx"],table_hash=r["table_hash"],gold=g,candidate=c,matches=v)

def summarize(rows):
    counts=Counter();surviving=Counter()
    for r in rows:
        g,c=r["gold"],r["candidate"]
        m=r["matches"]
        counts["exact"]+=int(g==c)
        for k in (1,5,9):
            if all(m[:k]):
                counts[f"accept_{k}"]+=1
                counts[f"exact_{k}"]+=int(g==c)
                counts[f"wrong_{k}"]+=int(g!=c)
        if g!=c and all(m):
            f="+".join(k for k,a,b in zip(("column","aggregate","condition"),g,c) if a!=b)
            surviving[f]+=1
    return dict(counts),dict(surviving)

def main(data,report,path):
    xs,rs=source(data,report)
    expected=list(oracle(xs,rs))
    actual=[json.loads(line) for line in open(path)]
    assert actual==expected
    counts,surviving=summarize(actual)
    rejected=0
    for key,val in (("idx",-1),("candidate",[-1,0,0]),("matches",[False]*9)):
        damaged=dict(actual[0],**{key:val})
        rejected+=int(damaged!=expected[0])
    gates=[len(actual)==4000,counts["exact"]==2846,counts["wrong_1"]==365,
           all(counts[f"exact_{k}"]==2846 for k in (1,5,9)),
           counts["wrong_9"]<=182,counts["wrong_9"]<=counts["wrong_5"],rejected==3]
    print(json.dumps({"counts":counts,"surviving_slot_differences":surviving,"controls_rejected":rejected,"gates":gates}))

if __name__=="__main__":
    main(*sys.argv[1:])
