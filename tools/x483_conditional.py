"""Finite version-space acquisition with typed predicates and counterfactual twins."""
from collections import Counter, defaultdict
from itertools import permutations, product
from pathlib import Path
import hashlib, json, random, time, resource, sys

SEEDS=(483041,483042,483043)
SCHEMAS=("copy","case","join")
MODES=("plain","category","number","delimiter","equal","novel","outside")
DOMAIN=("red","tan","blue","gold")
ARMS={"initial":0,"flat":2,"hash":2,"raw":2,"distinct":2,"distinct4":4,"full":12}
def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def tasks():
    for seed,schema in product(SEEDS,SCHEMAS):
        rng=random.Random(f"{seed}/{schema}")
        order=list(range(5));rng.shuffle(order)
        types=tuple("ccitt"[i] for i in order)
        def word():
            return rng.choice("AbCdEfGh") + "".join(rng.choices("aBcDeFgHiJkLmNoPqRsTuVwXyZ",k=5))
        rows=[]
        for group,n in (("demo",3),("pool",12),("test",24)):
            for j in range(n):
                c="red" if group=="demo" else "gold" if group=="test" and j%4==0 else rng.choice(DOMAIN[:3])
                d=c if group=="demo" else rng.choice(DOMAIN[:3])
                num=rng.randint(0,1) if group=="demo" else rng.randint(0,9)
                l,r=word(),word()
                if group!="demo":
                    if rng.random()<0.35:l=l[:3]+"-"+l[3:]
                    if rng.random()<0.3:r=l
                raw=(c,d,num,l,r)
                rows.append(tuple(raw[i] for i in order))
        assert len(set(rows))==39
        for mode in MODES:
            yield f"{seed}:{schema}:{mode}", schema, mode, order, types, rows

def reference(schema,mode,order,x):
    c,d,n,l,r=(x[order.index(i)] for i in range(5))
    flip={"plain":False,"category":c=="tan","number":n>=5,"delimiter":"-" in l,"equal":c!=d,"novel":c=="gold","outside":c=="gold"}[mode]
    if mode=="outside" and flip:return l[::-1]
    if schema=="copy":return r if flip else l
    if schema=="case":return l.lower() if flip else l.upper()
    return r+":"+l if flip else l+":"+r

def grammar(types):
    cs=[i for i,t in enumerate(types) if t=="c"];ts=[i for i,t in enumerate(types) if t=="t"];ns=[i for i,t in enumerate(types) if t=="i"]
    atoms=[(op,i) for i in ts for op in ("copy","lower","upper")]+[("join",i,j) for i,j in permutations(ts,2)]
    preds=[("cat",i,v) for i in cs for v in DOMAIN]+[("eq",*cs),("eq",*ts)]+[("ge",i,v) for i in ns for v in (2,5,8)]+[("dash",i) for i in ts]
    return atoms,preds,[(None,a,a) for a in atoms]+[(p,a,b) for p in preds for a,b in permutations(atoms,2)]

def atom(a,x):
    op,i,*rest=a;v=x[i]
    if op=="copy":return v
    if op=="lower":return v.lower()
    if op=="upper":return v.upper()
    return v+":"+x[rest[0]]

def pred(p,x):
    op,i,*r=p
    if op=="cat":return x[i]==r[0]
    if op=="eq":return x[i]==x[r[0]]
    if op=="ge":return x[i]>=r[0]
    return "-" in x[i]

def vector(p,rows):
    cond,a,b=p
    return tuple(atom(a if cond is None or pred(cond,x) else b,x) for x in rows)

def choose(arm,live,vec,pool,rows):
    if arm in ("hash","full"):return min(pool,key=lambda i:digest(rows[i]))
    reps=live
    if arm.startswith("distinct"):
        reps=list({tuple(vec[h][i] for i in pool):h for h in live}.values())
    def key(i):
        c=Counter(vec[h][i] for h in reps)
        return max(c.values(),default=0),sum(v*v for v in c.values()),digest(rows[i])
    return min(pool,key=key)

def record(path):
    start=time.process_time();receipt=[];counts=defaultdict(Counter)
    for key,schema,mode,order,types,rows in tasks():
        ats,ps,gs=grammar(types)
        vec=[vector(p,rows) for p in gs]
        gold=lambda i:reference(schema,mode,order,rows[i])
        demo={i:gold(i) for i in range(3)}
        arms={}
        for arm,budget in ARMS.items():
            live=[h for h,v in enumerate(vec) if (arm!="flat" or h<len(ats)) and all(v[i]==y for i,y in demo.items())]
            pool=list(range(3,15));obs=dict(demo);events=[]
            for _ in range(budget):
                q=choose(arm,live,vec,pool,rows);y=gold(q);obs[q]=y
                live=[h for h in live if vec[h][q]==y];pool.remove(q)
                events.append([q,y,len(live)])
            outputs=[];c=Counter(queries=budget,tasks=1,survivors=len(live))
            for i in range(15,39):
                y=gold(i);vs=[vec[h][i] for h in live]
                top=vs[0] if vs else None
                agree=top if len(set(vs))==1 else None
                seen=all(rows[i][j] in {rows[k][j] for k in obs} for j,t in enumerate(types) if t=="c")
                guarded=agree if seen else None
                row=[top,agree,guarded];outputs.append(row)
                for label in (mode,"all", "observable" if mode in MODES[1:5] else "other"):
                    t=counts[label+":"+arm];t["rows"]+=1;t["ceiling"]+=y in vs
                    for name,v in zip(("top","consensus","guarded"),row):
                        t[name+("_held" if v is None else "_correct" if v==y else "_wrong")]+=1
                if mode in ("plain","novel","outside") and rows[i][order.index(0)]=="gold":
                    counts["twins:"+arm]["rows"]+=1;counts["twins:"+arm]["held"]+=agree is None
            for label in (mode,"all","observable" if mode in MODES[1:5] else "other"):counts[label+":"+arm].update(c)
            arms[arm]={"events":events,"survivors":len(live),"outputs":outputs}
        receipt.append({"task":key,"arms":arms})
    Path(path).write_text(json.dumps(receipt,sort_keys=True,separators=(",",":")))
    return {"counts":{k:dict(v) for k,v in counts.items()},"digest":digest(receipt),"cpu_s":time.process_time()-start,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
if __name__=="__main__":
    print(json.dumps(record(sys.argv[1]),sort_keys=True,indent=2))
