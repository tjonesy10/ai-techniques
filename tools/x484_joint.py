"""Exact typed conditional families; joint and same-signature shift."""
import hashlib, json, random, time, resource, sys
from itertools import product, combinations, permutations
from collections import Counter, defaultdict
from pathlib import Path

SEEDS=(484041,484042,484043)
SCHEMAS=("copy","case","join")
MODES=("plain","single","and","xor","missing","reverse","suffix")
ARMS={"single4":4,"single16":16,"pair4":4,"pair8":8,"pair16":16,"pairhash4":4}
CATS=("red","tan","blue")
GRID=list(product(CATS,(1,4,7),(False,True)))
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def groups():
    for seed,schema in product(SEEDS,SCHEMAS):
        rng=random.Random(f"{seed}/{schema}")
        order=list(range(4));rng.shuffle(order)
        types=tuple("citt"[i] for i in order)
        def row(c,n,d,marker=False):
            def word():
                return rng.choice("ABCDEF")+"".join(rng.choices("abcdefghijkLmnoPqrstuvwxyz",k=4))
            l=word()[:2]+"Q"+word()[:2]+("Q" if marker else rng.choice("abcdef"))
            if d:l=l[:3]+"-"+l[3:]
            raw=(c,n,l,word())
            return tuple(raw[i] for i in order)
        rows=[row(c,1,False) for c in ("red","tan","red")]
        slots=[x for x in GRID if x[:2]!=("tan",7)]
        rng.shuffle(slots)
        rows += [row(*x) for x in slots]
        rows += [row(*x,marker=m) for x in GRID for m in (False,True)]
        assert len(rows)==55 and len(set(rows))==55
        yield f"{seed}:{schema}",schema,order,types,rows

def reference(schema,mode,order,row):
    c,n,l,r=(row[order.index(i)] for i in range(4))
    if (mode=="reverse" and c=="tan" and n>=7) or (mode=="suffix" and l.endswith("Q")):return l[::-1]
    flip={"plain":False,"single":n>=4,"and":c=="blue" and n>=4,"xor":(c=="blue")!=(n>=4),"missing":c=="tan" and n>=7,"reverse":False,"suffix":False}[mode]
    if schema=="case":return l.lower() if flip else l.upper()
    if flip:l,r=r,l
    return l if schema=="copy" else l+":"+r

def grammar(types,rows):
    ts=[i for i,t in enumerate(types) if t=="t"];c=types.index("c");n=types.index("i")
    atoms=[tuple(f(row[i]) for row in rows) for i in ts for f in (str,str.lower,str.upper)]
    atoms += [tuple(row[i]+":"+row[j] for row in rows) for i,j in permutations(ts,2)]
    pred=[tuple(row[c]==v for row in rows) for v in CATS]+[tuple(row[n]>=v for row in rows) for v in (4,7)]+[tuple("-" in row[i] for row in rows) for i in ts]
    masks=list(pred)
    for p,q in combinations(pred,2):
        for s,t in product((False,True),repeat=2):masks.append(tuple(a==s and b==t for a,b in zip(p,q)))
        masks.append(tuple(a!=b for a,b in zip(p,q)))
    vec=list(atoms)
    for mask in masks:
        for a,b in permutations(atoms,2):vec.append(tuple(x if k else y for k,x,y in zip(mask,a,b)))
    assert len(vec)==6280
    return vec,list(zip(*pred)),8+7*56

def score(path):
    st=time.process_time();reference_cpu=0.;receipt=[];counts=defaultdict(Counter)
    for key,schema,order,types,rows in groups():
        vec,sigs,cut=grammar(types,rows)
        pairs=list(combinations(range(7),2))
        keys=[digest(row) for row in rows]
        c,n=types.index("c"),types.index("i")
        for mode in MODES:
            tic=time.process_time()
            ref=[reference(schema,mode,order,row) for row in rows]
            reference_cpu+=time.process_time()-tic
            task={"task":key+":"+mode,"arms":{}}
            for arm,budget in ARMS.items():
                obs=[0,1,2];pool=list(range(3,19))
                live=[i for i,v in enumerate(vec[:cut] if arm.startswith("single") else vec) if all(v[j]==ref[j] for j in obs)]
                events=[]
                for _ in range(budget):
                    reps=list({tuple(vec[h][j] for j in pool):h for h in live}.values())
                    def priority(j):
                        bucket=Counter(vec[h][j] for h in reps)
                        return max(bucket.values(),default=0),sum(v*v for v in bucket.values()),keys[j]
                    q=min(pool,key=(lambda j:keys[j]) if "hash" in arm else priority)
                    pool.remove(q);obs.append(q);live=[h for h in live if vec[h][q]==ref[q]]
                    events.append([q,ref[q],len(live)])
                outputs=[]
                seen_c={rows[i][c] for i in obs};seen_n={rows[i][n] for i in obs}
                seen_sig={sigs[i] for i in obs}
                seen_pairs=[{(sigs[i][a],sigs[i][b]) for i in obs} for a,b in pairs]
                for j in range(19,55):
                    vs={vec[h][j] for h in live};top=vec[live[0]][j] if live else None
                    cons=top if len(vs)==1 else None
                    marginal=cons if rows[j][c] in seen_c and rows[j][n] in seen_n else None
                    pair=cons if all((sigs[j][a],sigs[j][b]) in s for (a,b),s in zip(pairs,seen_pairs)) else None
                    exact=cons if sigs[j] in seen_sig else None
                    out=[top,cons,marginal,pair,exact];outputs.append(out)
                    labels=["all",mode]
                    if rows[j][c]=="tan" and rows[j][n]==7 and mode in ("plain","missing","reverse"):labels.append("missing_twins")
                    if mode=="suffix" and (j-19)%2==1 and (rows[j][c],rows[j][n])!=("tan",7):labels.append("suffix_observed_cell")
                    if mode in ("and","xor"):labels.append("interaction")
                    for label in labels:
                        t=counts[label+":"+arm];t["rows"]+=1;t["ceiling"]+=ref[j] in vs
                        for name,v in zip(("top","consensus","marginal","pair","signature"),out):
                            t[name+("_held" if v is None else "_correct" if v==ref[j] else "_wrong")]+=1
                task["arms"][arm]={"events":events,"survivors":len(live),"outputs":outputs}
                for label in ("all",mode):counts[label+":"+arm].update(queries=budget,tasks=1)
            receipt.append(task)
    Path(path).write_text(json.dumps(receipt,sort_keys=True,separators=(",",":")))
    return {"counts":{k:dict(v) for k,v in counts.items()},"digest":digest(receipt),"cpu_s":time.process_time()-st,"reference_cpu_s":reference_cpu,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
if __name__=="__main__":print(json.dumps(score(sys.argv[1]),sort_keys=True))
