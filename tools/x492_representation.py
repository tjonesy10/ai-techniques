"""Closed-form readout and additive order branch on pinned PAWS-Wiki."""
import collections, difflib, hashlib, json, math, re, resource, sys, time, unicodedata
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq

HASHES={'train':'8dc9ad3e5f30ad9a86b290fe236d528ef23a5751fec9a35d99cbacf68ba277cf','validation':'7760d829453764ba342a6f562809a8ed21c2c3eec3fd9ffa544089f145d42f6d','test':'ae342ff12bb84b84b95f468abf5db6cb7c7bd578271299fe9c99be75b8132f4d'}
LAMBDAS=(.01,.1,1,10,100)
def tokens(s):return re.findall(r'\w+|[^\w\s]',unicodedata.normalize('NFKC',s).casefold())
def get_rows(root,split):
    p=root/(split+'.parquet')
    if hashlib.sha256(p.read_bytes()).hexdigest()!=HASHES[split]:raise ValueError('source hash')
    rows=pq.read_table(p).to_pylist()
    if len({r['id'] for r in rows})!=len(rows):raise ValueError('duplicate id')
    return rows
def canonical(a,b):return tuple(sorted((tuple(sorted(a.items())),tuple(sorted(b.items())))))
def base(a,b):
    ca,cb=collections.Counter(a),collections.Counter(b); n,m=sorted((len(a),len(b))); sa,sb=sorted((len(ca),len(cb)))
    inter=sum((ca&cb).values()); common=len(ca.keys()&cb.keys()); union=len(ca.keys()|cb.keys())
    exact=ca==cb
    return [1,n/100,m/100,n/max(1,m),inter/max(1,m),inter/max(1,n+m-inter),common/max(1,union),sa/max(1,sb),sum(v*v for v in ca.values())/max(1,len(a)**2)+sum(v*v for v in cb.values())/max(1,len(b)**2),float(exact)],exact,canonical(ca,cb)
def recurrent_pairs(a):
    counts=collections.Counter(); prior=None
    for word in a:
        if prior is not None:counts[prior,word]+=1
        prior=word
    return counts
def order(a,b):
    # canonical orientation makes SequenceMatcher (which can be asymmetric) symmetric.
    a,b=sorted((a,b)); n=max(1,len(a),len(b)); m=max(1,min(len(a),len(b)))
    ca,cb=recurrent_pairs(a),recurrent_pairs(b)
    inter=sum((ca&cb).values())
    prefix=next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),min(len(a),len(b)))
    suffix=next((i for i,(x,y) in enumerate(zip(reversed(a),reversed(b))) if x!=y),min(len(a),len(b)))
    u=set(x for x,c in collections.Counter(a).items() if c==1)&set(x for x,c in collections.Counter(b).items() if c==1)
    xa=[x for x in a if x in u]; yb={x:i for i,x in enumerate(x for x in b if x in u)}
    ranks=[yb[x] for x in xa]; inv=sum(x>y for i,x in enumerate(ranks) for y in ranks[i+1:])
    return [1,inter/max(1,n-1),sum(x==y for x,y in zip(a,b))/n,prefix/n,suffix/n,difflib.SequenceMatcher(None,a,b,autojunk=False).ratio(),inv/max(1,len(ranks)*(len(ranks)-1)/2),sum(abs(i-v) for i,v in enumerate(ranks))/max(1,len(ranks)**2)]
def features(rows):
    bases=[]; orders=[]; gates=[]; keys=[]; bcpu=ocpu=0
    for r in rows:
        t=time.process_time(); a,b=tokens(r['sentence1']),tokens(r['sentence2']); v,g,k=base(a,b); bcpu+=time.process_time()-t
        t=time.process_time(); o=order(a,b); ocpu+=time.process_time()-t
        bases.append(v);orders.append(o);gates.append(g);keys.append(k)
    return np.array(bases),np.array(orders),np.array(gates,dtype=bool),keys,bcpu,ocpu
def fit(a,y):
    return [np.linalg.solve(a.T@a+l*np.eye(a.shape[1]),a.T@y) for l in LAMBDAS]
def choose(ws,a,y,offset=0):
    scores=[float(np.mean((offset+a@w>=0)==(y>0))) for w in ws]
    i=int(np.argmax(scores));return ws[i],LAMBDAS[i],scores
def collision(keys,y):
    groups={}
    for k,v in zip(keys,y):
        counts=groups.setdefault(k,[0,0]);counts[int(v>0)]+=1
    bad=[v for v in groups.values() if min(v)>0]
    return {'groups':len(groups),'mixed_groups':len(bad),'mixed_rows':sum(sum(v) for v in bad),'minimum_errors':sum(min(v) for v in bad)}
def metrics(pred,y,g):
    return {'correct':int(np.sum(pred==(y>0))),'n':len(y),'equal_correct':int(np.sum((pred==(y>0))&g)),'equal_n':int(g.sum()),'other_correct':int(np.sum((pred==(y>0))&~g)),'other_n':int((~g).sum())}
def main():
    src,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
    begin=time.process_time(); setup=time.monotonic()
    rows={s:get_rows(src,s) for s in ('train','validation')}; setup_wall=time.monotonic()-setup
    x={};y={}
    t=time.process_time()
    for s,r in rows.items():
        x[s]=features(r);y[s]=np.array([2*v['label']-1 for v in r],dtype=np.float64)
    feature_fit_cpu=time.process_time()-t
    a,b,g,*_=x['train']; av,bv,gv,*_=x['validation']; tr=y['train']; va=y['validation']
    t=time.process_time()
    w,lam,vals=choose(fit(a,tr),av,va)
    base_weight_sha=hashlib.sha256(w.tobytes()).hexdigest();residual=tr-a@w
    # Optimize residual on exact-equality training stratum; validation includes entire gate.
    q,plam,pvals=choose(fit(b[g],residual[g]),bv[gv],va[gv],(av@w)[gv])
    j,jlam,jvals=choose(fit(np.column_stack((a,b)),tr),np.column_stack((av,bv)),va)
    fit_cpu=time.process_time()-t
    if hashlib.sha256(w.tobytes()).hexdigest()!=base_weight_sha:raise AssertionError('base weights mutated')
    # Only now access test data.
    rows['test']=get_rows(src,'test'); r=rows['test']; a,b,g,keys,base_cpu,order_cpu=features(r)
    yy=np.array([2*v['label']-1 for v in r],dtype=np.float64)
    t=time.process_time(); score=a@w;read_base=time.process_time()-t
    t=time.process_time(); patched=score.copy();patched[g]+=b[g]@q;read_patch=time.process_time()-t
    t=time.process_time();joint=np.column_stack((a,b))@j;read_joint=time.process_time()-t
    if not (np.isfinite(score).all() and np.isfinite(patched).all() and np.isfinite(joint).all()):raise ValueError('nonfinite output')
    majority=np.full(len(yy),np.mean(tr)>0)
    ms={name:metrics(p,yy,g) for name,p in [('majority',majority),('base',score>=0),('patch',patched>=0),('joint',joint>=0)]}
    # Measure selective extraction separately (fixed order, no test label involvement).
    t=time.process_time()
    for v,flag in zip(r,g):
        if flag:order(tokens(v['sentence1']),tokens(v['sentence2']))
    selective_cpu=time.process_time()-t
    collision_exact=collision(keys,yy);collision_scalar=collision([tuple(v) for v in a],yy)
    receipts=[{'id':v['id'],'gate':bool(g[i]),'base':float(score[i]),'patch':float(patched[i]),'joint':float(joint[i]),'majority':bool(majority[i])} for i,v in enumerate(r)]
    summary={'metrics':ms,'exact_collision':collision_exact,'scalar_collision':collision_scalar,'weights':{'base':w.tolist(),'patch':q.tolist(),'joint':j.tolist()},'lambda':{'base':lam,'patch':plam,'joint':jlam},'validation_accuracy':{'base':vals,'patch_equal':pvals,'joint':jvals},'cpu_s':{'fit_features':feature_fit_cpu,'fit':fit_cpu,'base_feature':base_cpu,'all_order_feature':order_cpu,'selective_order_feature':selective_cpu,'base_readout':read_base,'patch_readout':read_patch,'joint_readout':read_joint,'total':time.process_time()-begin},'setup_wall_s':setup_wall,'rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'base_weight_sha256':base_weight_sha,'outside_exact':bool(np.array_equal(score[~g],patched[~g])),'gate_cpu_per_correct_ratio':((base_cpu+selective_cpu+read_base+read_patch)/ms['patch']['correct'])/((base_cpu+read_base)/ms['base']['correct'])}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');(out/'receipts.jsonl').write_text(''.join(json.dumps(v)+'\n' for v in receipts))
if __name__=='__main__':main()
