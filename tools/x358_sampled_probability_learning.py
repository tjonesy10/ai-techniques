"""Learn probability models from observed labels without oracle supervision."""
import argparse,collections,hashlib,itertools,json,math,resource,sys,time
from pathlib import Path
from tools.x353_exact_query_value import source_verified,scalar_world,grouped,HIDDEN
from tools.x354_probability_forecast import aggregate
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/"runs/X358-heldout-001"
HELD=35820261227;SEEDS=tuple(range(35820261228,35820261233));BUDGETS=(32,128,512,2048)
ACTIVE={"full":tuple(range(9)),"hidden":(0,2,4,5,6,7,8)}
METHODS=("global","type","nb","main","pair","marginal_main","marginal_pair","exact_type","oracle")
def js(x):return json.dumps(x,sort_keys=True,separators=(",",":"))+"\n"
def digest(x):return hashlib.sha256(js(x).encode()).hexdigest()
def load(p):return json.loads(p.read_text())
def save(p,x):p.write_text(js(x))
def prepare(source):
    source_verified(source);sys.path.insert(0,str(source/"src"))
    import numpy as np
    from probabilitybench.tasks.world import RichFiniteWorld
    w=RichFiniteWorld("paper_review",nuisance_count=0);world=scalar_world()
    tabs=[grouped(world,h) for h in (HIDDEN[0],HIDDEN[2])];types=grouped(world,tuple(range(1,9)))
    def codes(a):
        c=[]
        for k in w.core_keys:
            if k not in a.visible:c.append(None);continue
            v=a.visible[k];n=sum(v>=t for t in (2.5,3.5)) if k in ("evidence","clarity") else w.core_field_values[k].index(v)
            assert n==w.core_code(k,v);c.append(n)
        return c
    batches={};ids=set()
    for seed,n in [(HELD,512)]+[(s,2048) for s in SEEDS]:
        full=w.generate_dataset(n,[],np.random.default_rng(seed))
        masked=w.generate_dataset(n,[w.core_keys[j] for j in HIDDEN[2]],np.random.default_rng(seed)) if seed==HELD else [None]*n
        rows=[]
        for a,b in zip(full,masked,strict=True):
            assert a.case_id not in ids;ids.add(a.case_id);x=codes(a);assert set(x)<=set(range(3))
            row={"id":a.case_id,"x":x,"y":int(a.true_outcome=="accept")}
            if b is not None:
                assert a.case_id==b.case_id and a.true_outcome==b.true_outcome
                h=codes(b);assert h==[v if j in ACTIVE["hidden"] else None for j,v in enumerate(x)]
                p=[tabs[0][tuple(x)][1],tabs[1][tuple(h)][1]]
                assert abs(p[0]-a.posterior["accept"])<1e-10 and abs(p[1]-b.posterior["accept"])<1e-10
                row.update(p=p,type_p=types[(x[0],)+(None,)*8][1])
            rows.append(row)
        batches[str(seed)]=rows
    assert len(ids)==512+5*2048;return batches
def features(active,pair):
    f=[(j,v) for j in active for v in range(3)]
    if pair:f.extend((i,a,j,b) for i,j in itertools.combinations(active,2) for a in range(3) for b in range(3))
    return f
def dense(x,active,pair):
    import numpy as np
    return np.asarray([(x[:,f[0]]==f[1]) if len(f)==2 else ((x[:,f[0]]==f[1])&(x[:,f[2]]==f[3])) for f in features(active,pair)],dtype=np.float64).T.copy()
def fit_counts(x,y):
    import numpy as np
    label=np.bincount(y,minlength=2)+1;bt=np.ones((3,2),dtype=int);nb=np.ones((2,9,3),dtype=int);nov=np.ones((3,3),dtype=int);val=np.ones((3,3,3,3),dtype=int)
    for a,b in zip(x,y,strict=True):
        bt[a[0],b]+=1
        for j,v in enumerate(a):nb[b,j,v]+=1
        nov[a[0],a[1]]+=1;val[a[4],a[6],a[0],a[3]]+=1
    return {k:v.tolist() for k,v in dict(label=label,by_type=bt,nb=nb,nov=nov,val=val).items()}
def sigmoid(x):return 1/(1+math.exp(-x)) if x>=0 else math.exp(x)/(1+math.exp(x))
def scalar_logistic(row,c,active,pair):
    return sigmoid(c["bias"]+math.fsum(w for f,w in zip(features(active,pair),c["coef"],strict=True) if row[f[0]]==f[1] and (len(f)==2 or row[f[2]]==f[3])))
def scalar_nb(row,c,active):
    a=[math.log(c["label"][b]/sum(c["label"]))+math.fsum(math.log(c["nb"][b][j][row[j]]/sum(c["nb"][b][j])) for j in active) for b in (0,1)]
    return sigmoid(a[1]-a[0])
def scalar_marginal(row,c,m,pair):
    nov=c["nov"][row[0]];val=c["val"][row[4]][row[6]][row[0]];q=[]
    for a,b in itertools.product(range(3),repeat=2):
        z=list(row);z[1]=a;z[3]=b;q.append(nov[a]/sum(nov)*val[b]/sum(val)*scalar_logistic(z,m,ACTIVE["full"],pair))
    return math.fsum(q)
def fit(rows):
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    x=np.asarray([r["x"] for r in rows],dtype=int);y=np.asarray([r["y"] for r in rows],dtype=int)
    assert set(y)=={0,1}
    t=time.process_time();c=fit_counts(x,y);times={"counts":time.process_time()-t};models={}
    for r,active in ACTIVE.items():
        models[r]={}
        for k in ("main","pair"):
            t=time.process_time();clf=LogisticRegression(C=1,fit_intercept=True,solver="lbfgs",max_iter=1000)
            clf.fit(dense(x,active,k=="pair"),y)
            models[r][k]={"bias":float(clf.intercept_[0]),"coef":clf.coef_[0].tolist(),"n_iter":int(clf.n_iter_[0])};times[r+"_"+k]=time.process_time()-t
    return dict(counts=c,models=models,fit_cpu_s=times)
def vector_predict(bundle,held,regime):
    import numpy as np
    active=ACTIVE[regime];x=np.asarray([r["x"] for r in held],dtype=int)
    if regime=="hidden":x[:,[1,3]]=-1
    c=bundle["counts"];m=bundle["models"];y=np.asarray(c["label"]);bt=np.asarray(c["by_type"]);nb=np.asarray(c["nb"]);out={};cost={}
    def measured(k,fn):
        t=time.process_time();out[k]=np.asarray(fn(),dtype=np.float64).tolist();cost[k]=time.process_time()-t
    def logit(k,z,r):
        h=m[r][k];return 1/(1+np.exp(-np.clip(dense(z,ACTIVE[r],k=="pair")@h["coef"]+h["bias"],-700,700)))
    def nb_pred():
        a=np.tile(np.log(y/y.sum()),(len(x),1))
        for j in active:
            v=nb[:,j,:];a+=np.log(v/v.sum(axis=1,keepdims=True))[:,x[:,j]].T
        return 1/(1+np.exp(-(a[:,1]-a[:,0])))
    def marg(k):
        if regime=="full":return out[k]
        nov=np.asarray(c["nov"])[x[:,0]];val=np.asarray(c["val"])[x[:,4],x[:,6],x[:,0]]
        nov=nov/nov.sum(axis=1,keepdims=True);val=val/val.sum(axis=1,keepdims=True)
        z=np.tile(x,(9,1));w=[]
        for i,(a,b) in enumerate(itertools.product(range(3),repeat=2)):
            z[i*len(x):(i+1)*len(x),1]=a;z[i*len(x):(i+1)*len(x),3]=b;w.append(nov[:,a]*val[:,b])
        return (logit(k,z,"full").reshape(9,len(x))*np.asarray(w)).sum(axis=0)
    measured("global",lambda:np.full(len(x),y[1]/y.sum()));measured("type",lambda:bt[x[:,0],1]/bt[x[:,0]].sum(axis=1));measured("nb",nb_pred)
    for k in ("main","pair"):measured(k,lambda k=k:logit(k,x,regime))
    for k in ("main","pair"):measured("marginal_"+k,lambda k=k:marg(k))
    measured("exact_type",lambda:[r["type_p"] for r in held]);measured("oracle",lambda:[r["p"][regime=="hidden"] for r in held])
    return out,cost
def summarize(receipts,held):
    g={}
    for a in receipts:
        for r,ys in a["predictions"].items():
            for k,qs in ys.items():
                assert len(qs)==512 and all(0<=q<=1 and math.isfinite(q) for q in qs)
                g[a["seed"],a["budget"],r,k]=aggregate([(h["p"][r=="hidden"],q,"accept" if h["y"] else "reject") for h,q in zip(held,qs,strict=True)])
    means={}
    for n in BUDGETS:
        means[str(n)]={}
        for r in ACTIVE:
            means[str(n)][r]={}
            for k in METHODS:
                z=[g[s,n,r,k] for s in SEEDS];means[str(n)][r][k]={m:math.fsum(t[m] for t in z)/len(z) for m in ("mse","brier","kl","accuracy","expected_error","mean_regret")}
    def wins(n,r,k,b):return sum(g[s,n,r,k]["mse"]<g[s,n,r,b]["mse"] for s in SEEDS)
    gates={"main_512_vs_type_both":all(means["512"][r]["main"]["mse"]<means["512"][r]["type"]["mse"] and wins(512,r,"main","type")>=4 for r in ACTIVE),"marginal_hidden_512":wins(512,"hidden","marginal_main","main")>=4,"pair_2048":all(means["2048"][r]["pair"]["mse"]<means["2048"][r]["main"]["mse"] for r in ACTIVE),"marginal_regret_512":means["512"]["hidden"]["marginal_main"]["mean_regret"]<means["512"]["hidden"]["type"]["mean_regret"]}
    return dict(means=means,gates=gates,wins={"main_vs_type_512":{r:wins(512,r,"main","type") for r in ACTIVE},"marginal_hidden_512":wins(512,"hidden","marginal_main","main")},per_seed=[dict(seed=s,budget=n,regime=r,method=k,**v) for (s,n,r,k),v in sorted(g.items())])
def pinned(source):
    z=prepare(source);m=load(DEST/"case-manifest.json")
    for s,rows in z.items():assert m[s]=={"n":len(rows),"sha256":digest(rows)} and load(DEST/f"cases-{s}.json")==rows
    return z
def run(source,out):
    z=pinned(source);held=z[str(HELD)];receipts=[];t=time.process_time();w=time.monotonic()
    for s in SEEDS:
        a=[]
        for n in BUDGETS:
            b=fit([{"x":r["x"],"y":r["y"]} for r in z[str(s)][:n]])
            pred={};cost={}
            for r in ACTIVE:pred[r],cost[r]=vector_predict(b,held,r)
            row=dict(seed=s,budget=n,bundle=b,predictions=pred,predict_cpu_s=cost,model_bytes=len(js(b).encode()));a.append(row);receipts.append(row)
        save(out/f"receipts-{s}.json",a)
    report=summarize(receipts,held);report["process"]=dict(cpu_s=time.process_time()-t,wall_s=time.monotonic()-w,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss);save(out/"report.json",report);return report
def audit(source,out):
    z=pinned(source);held=z[str(HELD)];allr=[];checks=0;errmax=0
    for s in SEEDS:
        receipts=load(out/f"receipts-{s}.json");assert [r["budget"] for r in receipts]==list(BUDGETS)
        for a in receipts:
            assert a["seed"]==s;tr=z[str(s)][:a["budget"]];c=a["bundle"]["counts"];m=a["bundle"]["models"]
            ys=collections.Counter(t["y"] for t in tr);bt=collections.Counter((t["x"][0],t["y"]) for t in tr);nov=collections.Counter((t["x"][0],t["x"][1]) for t in tr);val=collections.Counter((t["x"][4],t["x"][6],t["x"][0],t["x"][3]) for t in tr);nb=collections.Counter((t["y"],j,v) for t in tr for j,v in enumerate(t["x"]))
            assert c["label"]==[ys[b]+1 for b in (0,1)]
            for i in range(3):
                assert c["by_type"][i]==[bt[i,b]+1 for b in range(2)] and c["nov"][i]==[nov[i,b]+1 for b in range(3)]
            for b,j,v in itertools.product(range(2),range(9),range(3)):assert c["nb"][b][j][v]==nb[b,j,v]+1
            for e,r,t,v in itertools.product(range(3),repeat=4):assert c["val"][e][r][t][v]==val[e,r,t,v]+1
            for r,active in ACTIVE.items():
                for i,h in enumerate(held):
                    x=[v if j in active else None for j,v in enumerate(h["x"])]
                    q={"global":c["label"][1]/sum(c["label"]),"type":c["by_type"][x[0]][1]/sum(c["by_type"][x[0]]),"nb":scalar_nb(x,c,active),"exact_type":h["type_p"],"oracle":h["p"][r=="hidden"]}
                    for k in ("main","pair"):
                        q[k]=scalar_logistic(x,m[r][k],active,k=="pair");q["marginal_"+k]=scalar_marginal(x,c,m["full"][k],k=="pair") if r=="hidden" else q[k]
                    for k,v in q.items():
                        e=abs(v-a["predictions"][r][k][i]);assert e<1e-10,(s,a["budget"],r,k,i,e);errmax=max(errmax,e);checks+=1
            allr.append(a)
    saved=load(out/"report.json");assert summarize(allr,held)=={k:v for k,v in saved.items() if k!="process"}
    a=next(a for a in allr if a["seed"]==SEEDS[0] and a["budget"]==512);b=fit([{"x":t["x"],"y":t["y"]} for t in z[str(SEEDS[0])][:512]])
    assert b["counts"]==a["bundle"]["counts"]
    for r in ACTIVE:
        for k in ("main","pair"):
            m=b["models"][r][k];old=a["bundle"]["models"][r][k];assert max(abs(x-y) for x,y in zip([m["bias"]]+m["coef"],[old["bias"]]+old["coef"],strict=True))<1e-10
        p,_=vector_predict(b,held,r);assert max(abs(x-y) for k in METHODS for x,y in zip(p[k],a["predictions"][r][k],strict=True))<1e-10
    result=dict(verified_predictions=checks,max_abs_error=errmax,source_cases=512+5*2048,repeated_budget=512,repeated_seed=SEEDS[0],replayed_metrics=True);save(out/"audit.json",result);return result
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--prepare",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    if a.prepare:
        m={}
        for s,z in prepare(a.source).items():save(a.output/f"cases-{s}.json",z);m[s]={"n":len(z),"sha256":digest(z)}
        save(a.output/"case-manifest.json",m);return
    print(js(audit(a.source,a.output) if a.audit else run(a.source,a.output)))
if __name__=="__main__":main()
