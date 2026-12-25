"""Independent replay, sorted-sample score and exhaustive environment census."""
import json, random, sys, copy
from collections import Counter, defaultdict
from fractions import Fraction as F

def simulate(m,c,p,u,v):
    route,clean,ambig=map(int,f"{p:03b}")
    state=int(u < [20+5*c,10+3*c][route])
    action=[clean,ambig][state]
    if action==0: return 5-route
    cutoff=([12+2*c,32+2*c] if m=="mild" else [2+c,8+c])[state]
    gain=([-1, -20][m=="severe"] if v<cutoff else 10+c%3)
    return gain-route

def metrics(samples):
    a=sorted(samples); n=len(a)
    mean=F(sum(a),n)
    negative=F(sum(x<0 for x in a),n)
    k,rem=divmod(n,10)
    tail=F(10*sum(a[:k])+ (rem*a[k] if rem else 0),n)
    return mean,mean-5*negative,tail,negative

def main(path,output):
    rows=json.load(open(path)); lookup={(r["mix"],r["seed"],r["blocks"],r["context"]):r for r in rows}
    assert len(rows)==len(lookup)==512
    oracle={}
    for m in ("mild","severe"):
        for c in range(8):
            for p in range(8):
                oracle[m,c,p]=metrics([simulate(m,c,p,u,v) for u in range(100) for v in range(100)])
    agg=defaultdict(list)
    def check(r,expected):
        m,seed,block,c=(r[k] for k in ("mix","seed","blocks","context"))
        assert m in ("mild","severe") and seed in range(920,928) and block in (4,16,64,256) and 0<=c<8
        assert len(expected)==8 and all(len(v)==block for v in expected)
        assert r["counts"]==[sorted([list(x) for x in Counter(s).items()]) for s in expected]
        vals=[metrics(s) for s in expected]
        assert r["estimates"]==[[str(v) for v in x[:3]] for x in vals]
        selected=[sorted(range(8),key=lambda p:(-vals[p][j],-vals[p][0],p))[0] for j in range(3)]
        assert r["selected"]==selected
        return vals
    example=None
    for m in ("mild","severe"):
        for seed in range(920,928):
            rng=random.Random(seed); samples=[[[] for p in range(8)] for c in range(8)]
            for block in range(1,257):
                for c in range(8):
                    for p in range(8):
                        samples[c][p].append(simulate(m,c,p,rng.randrange(100),rng.randrange(100)))
                if block not in (4,16,64,256): continue
                for c in range(8):
                    row=lookup[m,seed,block,c]; vals=check(row,samples[c])
                    if example is None: example=(copy.deepcopy(row),copy.deepcopy(samples[c]))
                    true=[oracle[m,c,p] for p in range(8)]
                    for j,p in enumerate(row["selected"]):
                        v=true[p]
                        agg[m,block,j].append((seed,float(v[0]),float(v[2]),float(v[3]),float(max(t[j] for t in true)-v[j]),float(abs(vals[p][2]-v[2]))))
    controls=[]
    for key in ("counts","estimates","selected","blocks","context"):
        row,s=copy.deepcopy(example)
        if key=="counts": row[key][0][0][0]+=1
        elif key=="estimates":row[key][0][2]="999"
        elif key=="selected":row[key][0]=(row[key][0]+1)%8
        elif key=="blocks":row[key]=16
        else:row[key]=9
        try: check(row,s)
        except AssertionError:controls.append(key)
        else: raise AssertionError("corruption admitted: "+key)
    summary={}
    for (m,b,j),rs in agg.items():
        assert len(rs)==64
        names=["mean","tail","negative","regret","tail_error"]
        summary[f"{m}/{b}/{['mean','penalty','histogram'][j]}"]={k:sum(r[i+1] for r in rs)/len(rs) for i,k in enumerate(names)}
        summary[f"{m}/{b}/{['mean','penalty','histogram'][j]}"]["seed_tail"]=[sum(r[2] for r in rs if r[0]==seed)/8 for seed in range(920,928)]
    oracle_summary={m:{["mean","penalty","tail"][j]:float(sum(max(oracle[m,c,p][j] for p in range(8)) for c in range(8))/8) for j in range(3)} for m in ("mild","severe")}
    json.dump(dict(summary=summary,oracle=oracle_summary,rows=len(rows),policy_scores=len(rows)*8,selected_evaluations=len(rows)*3,episodes=2*8*256*64,oracle_outcomes=len(oracle)*10000,controls=controls),open(output,"w"),indent=2)
if __name__=="__main__": main(*sys.argv[1:])
