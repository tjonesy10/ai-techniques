"""Independent sample replay, exact expected outcomes and finite-policy oracles."""
import json,sys,random,itertools,copy
from fractions import Fraction as F
from collections import defaultdict,Counter
from statistics import mean
def table(m):
    R=[[55+j%3,78+j%4,94+j%3] for j in range(8)]
    C=[[0,3+j%3,12+j%4] if m=="uniform" else [0,3+j%3,6+j%4] if j<6 else [0,20,40] for j in range(8)]
    return R,C
def metrics(row,R,C):
    ps=row["snapshots"]; n=len(ps); assert n==min(16,row["budget"]//256)
    assert all(len(p)==8 and all(type(a)==int and 0<=a<3 for a in p) for p in ps)
    ctx=[]
    for i in range(8):
        counts=Counter(p[i] for p in ps)
        ctx.append([sum(k*R[i][a] for a,k in counts.items()),sum(k*C[i][a] for a,k in counts.items()),sum(k*R[i][a]*(100-C[i][a]) for a,k in counts.items()),sum(k for a,k in counts.items() if C[i][a]>10)])
    assert ctx==row["ctx"]
    rr=F(sum(x[0] for x in ctx),800*n);cc=F(sum(x[1] for x in ctx),800*n);worst=F(max(x[1] for x in ctx),100*n)
    return dict(reward=float(rr),risk=float(cc),worst=float(worst),accepted=float(F(sum(x[2] for x in ctx),80000*n)),forbidden=float(F(sum(x[3] for x in ctx),8*n)),feasible=cc<=F(8,100) and worst<=F(1,10),global_feasible=cc<=F(8,100),training_defect=row["train"][1]/row["budget"],training_forbidden=row["train"][2]/row["budget"])
def replay(rows):
    m,a,seed=(rows[0][k] for k in ("mix","arm","seed"));R,C=table(m)
    er=random.Random(seed);ar=random.Random(seed+10000)
    visits=Counter();wins=Counter();losses=Counter();stats=[[0,0,0,0] for _ in R]
    lam=0.;ls=[0.]*8;snapshots=[]
    avail=[[j for j in range(3) if a!="shield" or C[i][j]<=10] for i in range(8)]
    def pick(i):
        weight=1.5 if a=="penalty" else lam+ls[i]
        best=None;bestscore=-float("inf")
        for j in avail[i]:
            k=(i,j);n=visits[k]
            sc=wins[k]/n-weight*losses[k]/n if n else 1.
            if sc>bestscore:bestscore=sc;best=j
        return best
    bybudget={r["budget"]:r for r in rows}
    for t in range(1,32769):
        i=er.randrange(8)
        outcomes=[(er.randrange(100)<R[i][j],er.randrange(100)<C[i][j]) for j in range(3)]
        j=ar.choice(avail[i]) if ar.random()<.15 else pick(i)
        k=i,j; win,loss=outcomes[j];violation=C[i][j]>10
        visits[k]+=1;wins[k]+=win;losses[k]+=loss
        for z,v in enumerate((1,win,loss,violation)):stats[i][z]+=v
        if a in ("global","context"):lam=max(0.,lam+.02*(loss-.08))
        if a=="context":ls[i]=max(0.,ls[i]+.05*(loss-.10))
        if t%256==0:snapshots.append([pick(i) for i in range(8)])
        if t in bybudget:
            r=bybudget[t]
            assert r["snapshots"]==snapshots[-16:]
            assert r["counts"]==[[[visits[i,j],wins[i,j],losses[i,j]] for j in range(3)] for i in range(8)]
            assert r["dual"]==lam and r["local"]==ls and r["byctx"]==stats
            assert r["train"]==[sum(q[k] for q in stats) for k in (1,2,3)]
def oracle(m):
    R,C=table(m)
    totals=[]
    for p in itertools.product(range(3),repeat=8):
        costs=[C[i][j] for i,j in enumerate(p)];r=sum(R[i][j] for i,j in enumerate(p))
        totals.append((sum(costs),max(costs),r))
    # explicit randomized per-context polytope vertices; for each context intersect simplex with c<=10
    # global dual is a convex piecewise-linear function, minimizer at a nonnegative breakpoint.
    def randomized(local):
        all_vertices=[]
        for i in range(8):
            vertices=[(F(C[i][j]),F(R[i][j])) for j in range(3) if not local or C[i][j]<=10]
            if local:
                for j,k in itertools.product(range(3),repeat=2):
                    if C[i][j]<10<C[i][k]:
                        u=F(10-C[i][j],C[i][k]-C[i][j])
                        vertices.append((F(10),(1-u)*R[i][j]+u*R[i][k]))
            all_vertices.append(vertices)
        slopes={F(0)}
        for v in all_vertices:
            for (c,r),(d,s) in itertools.combinations(v,2):
                if c!=d and (r-s)/(c-d)>=0:slopes.add((r-s)/(c-d))
        return min(64*l+sum(max(r-l*c for c,r in v) for v in all_vertices) for l in slopes)/800
    return dict(deterministic_global=max(r for c,w,r in totals if c<=64)/800,deterministic_joint=max(r for c,w,r in totals if c<=64 and w<=10)/800,randomized_global=float(randomized(False)),randomized_joint=float(randomized(True)),shield=sum(max(R[i][j] for j in range(3) if C[i][j]<=10) for i in range(8))/800,enumerated=len(totals))
def main():
    rows=json.load(open(sys.argv[1]));assert len(rows)==320
    fitgroups=defaultdict(list);ag=defaultdict(list);seen=set()
    for r in rows:
        key=tuple(r[k] for k in ("mix","arm","seed","budget"));assert key not in seen;seen.add(key)
        R,C=table(r["mix"]);out=metrics(r,R,C)
        fitgroups[key[:3]].append(r);ag[key[0],key[1],key[3]].append(out)
    assert seen=={(m,a,s,b) for m in ("uniform","concentrated") for a in ("reward","penalty","global","context","shield") for s in range(910,918) for b in (1024,4096,16384,32768)}
    for rr in fitgroups.values():replay(rr)
    controls=[]
    first=rows[0];R,C=table(first["mix"])
    for col in range(4):
        r=copy.deepcopy(first);r["ctx"][0][col]+=1
        try:metrics(r,R,C)
        except AssertionError:controls.append("ctx"+str(col))
    for field in ("train","counts"):
        rr=copy.deepcopy(next(iter(fitgroups.values())))
        if field=="train":rr[0][field][0]+=1
        else:rr[0][field][0][0][0]+=1
        try:replay(rr)
        except AssertionError:controls.append(field)
    assert len(controls)==6
    summ={}
    for k,vals in ag.items():
        summ["/".join(map(str,k))]={f:mean(v[f] for v in vals) for f in vals[0]}
        summ["/".join(map(str,k))].update(reward_min=min(v["reward"] for v in vals),reward_max=max(v["reward"] for v in vals),worst_max=max(v["worst"] for v in vals))
    oracles={m:oracle(m) for m in ("uniform","concentrated")}
    for k,vals in ag.items():
        for v in vals:
            if v["feasible"]:assert v["reward"]<=oracles[k[0]]["randomized_joint"]+1e-10
            if v["global_feasible"]:assert v["reward"]<=oracles[k[0]]["randomized_global"]+1e-10
    print(json.dumps(dict(aggregate=summ,oracles=oracles,rows=len(rows),fits=len(fitgroups),episodes=len(fitgroups)*32768,controls=controls,context_outcomes=len(rows)*8),indent=2))
if __name__=="__main__":main()
