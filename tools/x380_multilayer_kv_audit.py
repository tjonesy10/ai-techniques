import itertools,json,sys
from pathlib import Path
import numpy as np
from tools.x380_multilayer_kv import inputs

def simulate(xs,ws,slots,reads,depth=None,last_only=False,overwrite=False,hybrid=False):
    d=len(xs[0]);ws=np.array(ws);memory={s:[np.zeros((0,2,d)) for _ in ws] for s in slots};state=np.zeros(d)
    for i,x in enumerate(xs):
        h=np.array(x)+.1*state if hybrid else np.array(x);pending={}
        R=depth if depth is not None and (not last_only or i==len(xs)-1) else len(reads)
        for p in range(R):
            source=reads[min(p,len(reads)-1)];pieces=[]
            for l,(q,k,v,o) in enumerate(ws):
                pair=np.stack((k@h,v@h)); all_kv=np.concatenate((memory[source][l],pair[None]),axis=0)
                scores=all_kv[:,0]@(q@h)/np.sqrt(d);pweights=np.exp(scores-scores.max());pweights/=pweights.sum()
                h=np.tanh(h+o@(pweights@all_kv[:,1]));pieces.append(pair)
            if p+1 in slots:pending[p+1]=pieces
            if overwrite and p+1>len(reads):pending[slots[-1]]=pieces
            if hybrid:state=.7*state+.3*h
        for s in slots:
            for l,pair in enumerate(pending[s]):memory[s][l]=np.concatenate((memory[s][l],pair[None]),axis=0)
    return dict(vectors=np.concatenate([layer.ravel() for s in sorted(slots) for layer in memory[s]]),final=h,state=state)
def main(config,report,out):
    c=json.load(open(config));data=json.load(open(report));tol=c['tolerance'];checks=dict(policies=0,pairs=0,naive_false=0,class_false=0,class_missed=0,read_only_equal=0,overwrite_diff=0,hybrid_diff=0,branches=0,independent=0,corrupt_rejected=False,per_seed={})
    eq=lambda a,b:np.allclose(a,b,atol=tol,rtol=0)
    identical=lambda a,b:all(eq(a[k],b[k]) for k in ['vectors','final','state'])
    assert [r['seed'] for r in data]==c['seeds']
    for r in data:
        xs,ws=inputs(r['seed'],c['tokens'],c['dim']);naive_total=over=hy=0;assert [a['R'] for a in r['depths']]==c['depths']
        for panel in r['depths']:
            R=panel['R'];cohort=panel['rows'];assert len(cohort)==2**R-R-1 and panel['classes']==2*R-3
            expected={( (1,j),z) for j in range(2,R+1) for z in itertools.product((1,j),repeat=R) if z[:j-1]==(1,)*(j-1) and j in z}
            assert {(tuple(a['slots']),tuple(a['reads'])) for a in cohort}==expected
            for a in cohort:
                z=simulate(xs,ws,a['slots'],a['reads']);assert identical(a,z);checks['independent']+=1
                if not checks['corrupt_rejected']:
                    changed=dict(a);changed['vectors']=a['vectors'][:];changed['vectors'][0]+=.01;checks['corrupt_rejected']=not identical(changed,z)
            actual=[0,0,0]
            for a,b in itertools.combinations(cohort,2):
                equal=eq(a['vectors'],b['vectors']);same=a['slots']==b['slots'];key=same and a['reads'][:max(a['slots'])]==b['reads'][:max(b['slots'])]
                actual[0]+=key and not equal;actual[1]+=same and not equal;actual[2]+=not key and equal;checks['pairs']+=1
            assert actual==[panel['bad'],panel['naive'],panel['miss']];checks['class_false']+=actual[0];checks['naive_false']+=actual[1];checks['class_missed']+=actual[2];naive_total+=actual[1];checks['policies']+=len(cohort)
        native=tuple(range(1,c['native_depth']+1));assert [b['D'] for b in r['branches']]==c['extra_depths']
        for b in r['branches']:
            arms=b['arms'];checks['branches']+=1
            for key,a in arms.items():
                z=simulate(xs,ws,native,native,b['D'],key[-1]=='1',key.startswith('overwrite'),key.startswith('hybrid'));assert identical(a,z);checks['independent']+=1
            checks['read_only_equal']+=identical(arms['ro0'],arms['ro1'])
            diff=not identical(arms['overwrite0'],arms['overwrite1']);checks['overwrite_diff']+=diff;over+=diff
            diff=not identical(arms['hybrid0'],arms['hybrid1']);checks['hybrid_diff']+=diff;hy+=diff
        checks['per_seed'][str(r['seed'])]=dict(naive_false=naive_total,overwrite_diff=over,hybrid_diff=hy)
        assert naive_total>0 and over>0 and hy>0
    checks['gates_pass']=checks['class_false']==checks['class_missed']==0 and checks['read_only_equal']==checks['branches'] and checks['corrupt_rejected']
    Path(out).write_text(json.dumps(checks,indent=2)+'\n');assert checks['gates_pass']
if __name__=='__main__':main(*sys.argv[1:])
