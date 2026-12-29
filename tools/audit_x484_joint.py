"""Independent replay with separately enumerated grammar, truth and guards."""
from tools.x484_joint import groups, MODES, ARMS, digest
from pathlib import Path
from itertools import combinations
from collections import Counter
import copy, json, sys, time, resource

def expected(schema,mode,order,raw):
    c,n,x,y=[raw[order.index(i)] for i in range(4)]
    if mode=="suffix" and x[-1]=="Q" or mode=="reverse" and c=="tan" and n==7:return "".join(reversed(x))
    switch=False
    if mode=="single":switch=n!=1
    if mode=="and":switch=c=="blue" and n!=1
    if mode=="xor":switch=sum((c=="blue",n!=1))==1
    if mode=="missing":switch=c=="tan" and n==7
    if schema=="case":return str.lower(x) if switch else str.upper(x)
    pair=(y,x) if switch else (x,y)
    return ":".join(pair) if schema=="join" else pair[0]

def candidates(types,rows):
    t=[j for j,x in enumerate(types) if x=="t"];c=types.index("c");n=types.index("i")
    atoms=[]
    for j in t:
        for method in (lambda x:x,lambda x:x.lower(),lambda x:x.upper()):
            atoms.append(tuple(method(row[j]) for row in rows))
    for j in t:
        for k in t:
            if j!=k:atoms.append(tuple(f"{r[j]}:{r[k]}" for r in rows))
    signatures=[(r[c]=="red",r[c]=="tan",r[c]=="blue",r[n]!=1,r[n]==7,r[t[0]].count("-")>0,r[t[1]].count("-")>0) for r in rows]
    def condition(a,b=None,pattern=None):
        if b is None:return [s[a] for s in signatures]
        if pattern is None:return [s[a]+s[b]==1 for s in signatures]
        return [(s[a],s[b])==pattern for s in signatures]
    masks=[condition(i) for i in range(7)]
    for a,b in combinations(range(7),2):
        for pattern in [(False,False),(False,True),(True,False),(True,True)]:masks.append(condition(a,b,pattern))
        masks.append(condition(a,b))
    vec=list(atoms)
    for mask in masks:
        for i in range(8):
            for j in range(8):
                if i!=j:vec.append(tuple(atoms[i if p else j][k] for k,p in enumerate(mask)))
    return vec,signatures

def main(path):
    st=time.process_time();records=iter(json.loads(Path(path).read_text()));mutants=0;tasks=0;decisions=0
    for key,schema,order,types,rows in groups():
        vec,sigs=candidates(types,rows)
        for mode in MODES:
            rec=next(records);assert rec["task"]==key+":"+mode
            ref=[expected(schema,mode,order,r) for r in rows]
            rebuilt={"task":rec["task"],"arms":{}}
            for arm,budget in ARMS.items():
                live=[v for v in (vec[:400] if arm.startswith("single") else vec) if v[:3]==tuple(ref[:3])]
                obs={0,1,2};pool=set(range(3,19));events=[]
                for _ in range(budget):
                    distinct=set(tuple(v[j] for j in sorted(pool)) for v in live)
                    def rank(i):
                        buckets=Counter(v[sorted(pool).index(i)] for v in distinct)
                        return max(buckets.values(),default=0),sum(x*(x-1)+x for x in buckets.values()),digest(rows[i])
                    q=min(pool,key=(lambda i:digest(rows[i])) if "hash" in arm else rank)
                    live=[v for v in live if v[q]==ref[q]]
                    obs.add(q);pool.remove(q);events.append([q,ref[q],len(live)])
                out=[]
                c=types.index("c");n=types.index("i")
                for i in range(19,55):
                    vals=[v[i] for v in live];top=vals[0] if vals else None
                    agreed=top if vals and all(x==top for x in vals) else None
                    m=all(any(rows[j][k]==rows[i][k] for j in obs) for k in (c,n))
                    p=all(any(sigs[j][a]==sigs[i][a] and sigs[j][b]==sigs[i][b] for j in obs) for a,b in combinations(range(7),2))
                    s=any(sigs[i]==sigs[j] for j in obs)
                    out.append([top,agreed,agreed if m else None,agreed if p else None,agreed if s else None])
                    decisions+=1
                rebuilt["arms"][arm]={"events":events,"survivors":len(live),"outputs":out}
            assert rebuilt==rec,(key,mode)
            for field in range(4):
                broken=copy.deepcopy(rec);a=broken["arms"]["pair4"]
                if field==0:a["events"][0][0]=-1
                if field==1:a["events"][0][1]="INVALID"
                if field==2:a["outputs"][0][2]="INVALID"
                if field==3:a["survivors"]+=1
                assert broken!=rebuilt
                mutants+=1
            tasks+=1
    assert next(records,None) is None
    return {"tasks":tasks,"decisions":decisions,"mutants_rejected":mutants,"digest":digest(json.loads(Path(path).read_text())),"cpu_s":time.process_time()-st,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
if __name__=="__main__":print(json.dumps(main(sys.argv[1]),sort_keys=True))
