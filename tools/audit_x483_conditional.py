"""Independent exhaustive interpreter and replay; shares only fixture generator and constants."""
from tools.x483_conditional import tasks, ARMS, DOMAIN, MODES, digest
import copy, json, sys, time, resource
from pathlib import Path
from collections import Counter, defaultdict

def expected(schema,mode,order,row):
    v=[None]*5
    for i,j in enumerate(order):v[j]=row[i]
    a,b,k,x,y=v
    if mode=="outside" and a=="gold":return "".join(reversed(x))
    flag=(mode=="category" and a=="tan") or (mode=="number" and k>4) or (mode=="delimiter" and x.count("-")>0) or (mode=="equal" and a!=b) or (mode=="novel" and a=="gold")
    if schema=="case":return x.swapcase().lower() if flag else x.swapcase().upper()
    if flag:x,y=y,x
    return x if schema=="copy" else f"{x}:{y}"

def programs(types,rows):
    t=[i for i,x in enumerate(types) if x=="t"];c=[i for i,x in enumerate(types) if x=="c"];n=types.index("i")
    atoms=[]
    for i in t:
        atoms.extend([tuple(r[i] for r in rows),tuple(str.lower(r[i]) for r in rows),tuple(str.upper(r[i]) for r in rows)])
    for i in t:
        for j in t:
            if i!=j:atoms.append(tuple(f"{r[i]}:{r[j]}" for r in rows))
    masks=[]
    for i in c:
        for val in DOMAIN:masks.append(tuple(r[i]==val for r in rows))
    for ix in (c,t):masks.append(tuple(r[ix[0]]==r[ix[1]] for r in rows))
    for val in (2,5,8):masks.append(tuple(not r[n]<val for r in rows))
    for i in t:masks.append(tuple(r[i].count("-")!=0 for r in rows))
    out=list(atoms)
    for m in masks:
        for i,a in enumerate(atoms):
            for j,b in enumerate(atoms):
                if i!=j:out.append(tuple(a[k] if f else b[k] for k,f in enumerate(m)))
    return out,len(atoms)

def main(path):
    st=time.process_time();rec=json.loads(Path(path).read_text());counts=defaultdict(Counter);mutants=0;cases=0
    for task,got in zip(tasks(),rec,strict=True):
        key,schema,mode,order,types,rows=task
        assert key==got["task"]
        vec,na=programs(types,rows)
        ref=[expected(schema,mode,order,r) for r in rows]
        want={"task":key,"arms":{}}
        for arm,budget in ARMS.items():
            obs={0,1,2};pool=set(range(3,15));events=[]
            live=[v for i,v in enumerate(vec) if (arm!="flat" or i<na) and all(v[j]==ref[j] for j in obs)]
            for _ in range(budget):
                reps=live
                if arm.startswith("distinct"):
                    # Equivalent to quotient by future query behavior; first occurrence rather than last.
                    seen=set();reps=[]
                    for v in live:
                        z=tuple(v[i] for i in sorted(pool))
                        if z not in seen:seen.add(z);reps.append(v)
                def query(i):
                    if arm in ("hash","full"):return (digest(rows[i]),)
                    bucket={}
                    for v in reps:bucket[v[i]]=bucket.get(v[i],0)+1
                    a=list(bucket.values())
                    return max(a,default=0),sum(x*(x-1) for x in a)+sum(a),digest(rows[i])
                q=min(pool,key=query);obs.add(q);pool.remove(q)
                live=[v for v in live if v[q]==ref[q]];events.append([q,ref[q],len(live)])
            outputs=[]
            for j in range(15,39):
                vals=[v[j] for v in live]
                best=vals[0] if vals else None
                agreed=best if vals and all(x==best for x in vals) else None
                checked=agreed if all(any(rows[k][i]==rows[j][i] for k in obs) for i,typ in enumerate(types) if typ=="c") else None
                outputs.append([best,agreed,checked])
                for label in (mode,"all","observable" if mode in MODES[1:5] else "other"):
                    t=counts[label+":"+arm];t["rows"]+=1;t["ceiling"]+=ref[j] in vals
                    for name,v in zip(("top","consensus","guarded"),outputs[-1]):t[name+("_held" if v is None else "_correct" if v==ref[j] else "_wrong")]+=1
                if mode in ("plain","novel","outside") and rows[j][order.index(0)]=="gold":
                    counts["twins:"+arm]["rows"]+=1;counts["twins:"+arm]["held"]+=agreed is None
            for label in (mode,"all","observable" if mode in MODES[1:5] else "other"):
                counts[label+":"+arm].update(queries=budget,tasks=1,survivors=len(live))
            want["arms"][arm]={"events":events,"survivors":len(live),"outputs":outputs}
        assert want==got,(key,"mismatch")
        # Mutated receipts are compared to independent reconstructed result.
        for field in ("query","label","output","count"):
            m=copy.deepcopy(got);a=m["arms"]["distinct"]
            if field=="query":a["events"][0][0]=-1
            if field=="label":a["events"][0][1]="INVALID"
            if field=="output":a["outputs"][0][0]="INVALID"
            if field=="count":a["survivors"]+=1
            assert m!=want
            mutants+=1
        cases+=1
    return {"counts":{k:dict(v) for k,v in counts.items()},"digest":digest(rec),"cpu_s":time.process_time()-st,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"mutants_rejected":mutants,"tasks":cases}
if __name__=="__main__":print(json.dumps(main(sys.argv[1]),sort_keys=True,indent=2))
