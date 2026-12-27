"""Exact synthetic peer-review decision experiment; no real review judgments."""
import argparse, collections, functools, hashlib, itertools, json, math, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "runs/X353-heldout-001/source-manifest.json"
# Indices include contribution type at zero.
NOVELTY, VALIDITY = 1, 3
HIDDEN = ((), (NOVELTY,), (NOVELTY, VALIDITY))
WEIGHTS = ((17,12,20,18,7,7,8,11),(10,10,15,25,13,11,9,7),(9,18,13,25,9,10,8,8))
PRIOR = (.48,.27,.25)
VALIDITY_MASS = (.15,.35,.50)
EVIDENCE_MASS = ((.85,.13,.02),(.50,.30,.20),(.33,.29,.38))
ROBUSTNESS_MASS = ((.515,.27,.215),(.48,.27,.25),(.445,.27,.285))
SHOCK_MASS = (.001,.004,.015,.03,.09,.72,.09,.03,.015,.004,.001)
LOSSES = ((1,1),(3,1),(1,3))
COSTS = (.01,.025,.05)
TOL = 1e-10

def source_verified(source):
    manifest=json.loads(MANIFEST.read_text())
    for relative,digest in manifest["files"].items():
        assert hashlib.sha256((source/relative).read_bytes()).hexdigest()==digest,relative
    return len(manifest["files"])

def project(state,hidden):
    return tuple(None if i in hidden else v for i,v in enumerate(state))

def scalar_world():
    """Independent scalar assignment and shock enumeration from source specification."""
    out={}
    for s in itertools.product(range(3),repeat=9):
        t,n,g,v,e,c,r,p,l=s
        mass=math.prod((1/3,PRIOR[n],PRIOR[g],VALIDITY_MASS[v],EVIDENCE_MASS[v][e],
                        PRIOR[c],ROBUSTNESS_MASS[v][r],PRIOR[p],PRIOR[l]))
        score=sum(a*b for a,b in zip(WEIGHTS[t],s[1:]))+6*(e==c==2)+6*(v==r==2)
        posterior=math.fsum(w for shock,w in zip(range(-5,6),SHOCK_MASS) if v!=0 and score+10*shock>=115)
        out[s]=(mass,posterior)
    assert abs(math.fsum(m for m,p in out.values())-1)<TOL
    return out

def grouped(states,hidden):
    acc=collections.defaultdict(lambda:[0.,0.])
    for s,(m,p) in states.items():
        a=acc[project(s,hidden)];a[0]+=m;a[1]+=m*p
    return {key:(m,s/m) for key,(m,s) in acc.items()}

def author_world(source):
    sys.path.insert(0,str(source/"src"))
    from probabilitybench.tasks.world import RichFiniteWorld
    w=RichFiniteWorld("paper_review",nuisance_count=0)
    states={tuple(map(int,s)):(float(m),float(p)) for s,m,p in zip(w.base_states,w.base_masses,w.base_posteriors)}
    tables={}
    for hidden in ((),(NOVELTY,),(VALIDITY,),(NOVELTY,VALIDITY)):
        t=w.core_pattern_table([w.core_keys[j] for j in hidden])
        indices=[j for j in range(9) if j not in hidden]
        rows={}
        for codes,m,p in zip(t.codes,t.masses,t.posteriors):
            key=[None]*9
            for j,value in zip(indices,codes):key[j]=int(value)
            rows[tuple(key)]=(float(m),float(p))
        tables[hidden]=rows
    return states,tables

def compare(a,b):
    assert a.keys()==b.keys()
    mm=max(abs(a[k][0]-b[k][0]) for k in a)
    pm=max(abs(a[k][1]-b[k][1]) for k in a)
    assert max(mm,pm)<TOL
    return {"patterns":len(a),"max_mass_error":mm,"max_posterior_error":pm}

def terminal(p,A,R):
    return (A*(1-p),"accept") if A*(1-p)<R*p else (R*p,"reject")

def table_at(tables,s):
    return tables[tuple(i for i,v in enumerate(s) if v is None)][s]

def children(s,i):
    for v in range(3):
        yield s[:i]+(v,)+s[i+1:]

def evaluate(tables,A,R,c):
    high=tables[(NOVELTY,VALIDITY)]; full=tables[()]
    full_loss=math.fsum(m*terminal(p,A,R)[0] for m,p in full.values())
    def reduce_query(s,i,fn):
        mass,p=table_at(tables,s)
        rows=[(table_at(tables,k)[0]/mass,fn(k)) for k in children(s,i)]
        return (math.fsum(w*r[0] for w,r in rows),1+math.fsum(w*r[1] for w,r in rows),i)
    def stop(s):
        return terminal(table_at(tables,s)[1],A,R)[0],0,None
    @functools.lru_cache(None)
    def optimal(s):
        best=stop(s)
        for i in (NOVELTY,VALIDITY):
            if s[i] is None:
                cand=reduce_query(s,i,optimal)
                if cand[0]+c*cand[1]<best[0]+c*best[1]-1e-14:best=cand
        return best
    def fixed(s,order):
        if not order:return stop(s)
        return reduce_query(s,order[0],lambda q:fixed(q,order[1:]))
    def heuristic(s):
        p=table_at(tables,s)[1]
        if abs(p-A/(A+R))>.15:return stop(s)
        for i in (VALIDITY,NOVELTY):
            if s[i] is None:return reduce_query(s,i,heuristic)
        return stop(s)
    funcs={"none":stop,"novelty":lambda s:fixed(s,(NOVELTY,)),"validity":lambda s:fixed(s,(VALIDITY,)),
           "both":lambda s:fixed(s,(NOVELTY,VALIDITY)),"uncertainty_band":heuristic,"adaptive":optimal}
    report={}
    for name,fn in funcs.items():
        rows=[(m,fn(s)) for s,(m,p) in high.items()]
        loss=math.fsum(m*r[0] for m,r in rows); queries=math.fsum(m*r[1] for m,r in rows)
        first={label:math.fsum(m for m,r in rows if r[2]==i) for label,i in (("stop",None),("novelty",NOVELTY),("validity",VALIDITY))}
        report[name]={"loss":loss,"regret":loss-full_loss,"queries":queries,"total":loss+c*queries,"first":first}
    return full_loss,report,optimal

def audit_path(states,tables,optimal,A,R,c):
    # Independently traverse individual fully observed assignments and original
    # random outcome mass instead of aggregating conditional risks recursively.
    loss=queries=0.
    for s,(mass,p) in states.items():
        k=project(s,(NOVELTY,VALIDITY));n=0
        while (i:=optimal(k)[2]) is not None:
            assert k[i] is None
            k=k[:i]+(s[i],)+k[i+1:];n+=1
        action=terminal(table_at(tables,k)[1],A,R)[1]
        loss+=mass*(A*(1-p) if action=="accept" else R*p)
        queries+=mass*n
    return {"loss": loss,"queries":queries,"total":loss+c*queries}

def audit_receipt(receipt,expected):
    for row,truth in zip(receipt,expected,strict=True):
        assert row["cost"]==truth["cost"] and row["losses"]==truth["losses"]
        for k in ("loss","queries","total"):
            assert abs(row["policies"]["adaptive"][k]-truth["audit"][k])<TOL,(row["cost"],k)
    return True

def run(source):
    start=time.process_time()
    files=source_verified(source); alt=scalar_world(); actual,tables=author_world(source)
    parity={"states":compare(actual,alt)}
    for hidden,rows in tables.items():parity[str(hidden)]=compare(rows,grouped(alt,hidden))
    bayes={str(hidden):math.fsum(m*min(p,1-p) for m,p in tables[hidden].values()) for hidden in HIDDEN}
    result=[];audits=[]
    for A,R in LOSSES:
        for c in COSTS:
            floor,report,opt=evaluate(tables,A,R,c)
            result.append({"losses":[A,R],"cost":c,"full_info_loss":floor,"policies":report})
            audits.append({"losses":[A,R],"cost":c,"audit":audit_path(alt,tables,opt,A,R,c)})
    audit_receipt(result,audits)
    bad=json.loads(json.dumps(result));bad[0]["policies"]["adaptive"]["total"]+=.01
    try:audit_receipt(bad,audits)
    except AssertionError:corrupt=True
    else:corrupt=False
    gaps=[r["policies"]["none"]["total"]-r["policies"]["adaptive"]["total"] for r in result]
    gates={"parity":True,"dominance":all(r["policies"]["adaptive"]["total"]<=min(p["total"] for p in r["policies"].values())+TOL for r in result),
           "strict_improvement":max(gaps)>TOL,"independent_path_and_corruption":corrupt}
    return {"verified_source_files":files,"parity":parity,"bayes_error":bayes,"settings":result,"audits":audits,
            "max_gain":max(gaps),"gates":gates,"cpu_s":time.process_time()-start}

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    result=run(args.source)
    args.output.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:result[k] for k in ("parity","bayes_error","max_gain","gates","cpu_s")},indent=2))
if __name__=="__main__":main()
