import itertools,json,sys
from pathlib import Path
import numpy as np
from tools.x379_looped_kv import fixture

def simulate(xs,w,slots,reads,depth=None,last_only=False,overwrite=False):
    q,k,v,o=np.array(w); memory={s:np.zeros((0,2,len(xs[0]))) for s in slots}
    for i,x in enumerate(xs):
        h=np.array(x); pending={}
        R=depth if depth is not None and (not last_only or i==len(xs)-1) else len(reads)
        for p in range(R):
            pair=np.stack((k@h,v@h)); source=reads[min(p,len(reads)-1)]
            all_kv=np.concatenate((memory[source],pair[None]),axis=0)
            scores=all_kv[:,0]@(q@h)/np.sqrt(len(h))
            probs=np.exp(scores-scores.max());probs/=probs.sum()
            h=np.tanh(h+o@(probs@all_kv[:,1]))
            if p+1 in slots:pending[p+1]=pair
            if overwrite and p+1>len(reads):pending[slots[-1]]=pair
        for s in slots:memory[s]=np.concatenate((memory[s],pending[s][None]),axis=0)
    return np.concatenate([memory[s].ravel() for s in sorted(slots)]),h

def check(a,b,tol):return np.allclose(a,b,atol=tol,rtol=0)
def main(config,report,out):
    c=json.load(open(config)); rows=json.load(open(report)); tol=c['tolerance']; counts=dict(policies=0,pairs=0,naive_false=0,class_false=0,class_missed=0,read_only_equal=0,overwrite_diff=0,branches=0,independent=0,corrupt_rejected=False)
    assert [r['seed'] for r in rows]==c['seeds']
    for rec in rows:
        xs,w=fixture(rec['seed'],c['tokens'],c['dim']);naive_total=0;overwrite_total=0
        assert [d['R'] for d in rec['depths']]==c['depths']
        for d in rec['depths']:
            R=d['R']; cohort=d['rows']; assert len(cohort)==2**R-R-1 and d['classes']==2*R-3
            expected=set()
            for j in range(2,R+1):
                for read in itertools.product((1,j),repeat=R):
                    if read[:j-1]==(1,)*(j-1) and j in read:expected.add(((1,j),read))
            assert {(tuple(a['slots']),tuple(a['reads'])) for a in cohort}==expected
            for a in cohort:
                z,h=simulate(xs,w,a['slots'],a['reads']);assert check(z,a['vectors'],tol) and check(h,a['final'],tol)
                counts['independent']+=1
                if not counts['corrupt_rejected']:
                    altered=np.array(a['vectors']);altered[0]+=.01;counts['corrupt_rejected']=not check(z,altered,tol)
            actual=[0,0,0]
            for a,b in itertools.combinations(cohort,2):
                equal=check(a['vectors'],b['vectors'],tol);same=a['slots']==b['slots'];key_same=same and a['reads'][:max(a['slots'])]==b['reads'][:max(b['slots'])]
                actual[0]+=key_same and not equal;actual[1]+=same and not equal;actual[2]+=not key_same and equal
                counts['pairs']+=1
            assert actual==[d['bad'],d['naive'],d['miss']];counts['class_false']+=actual[0];counts['naive_false']+=actual[1];counts['class_missed']+=actual[2];naive_total+=actual[1];counts['policies']+=len(cohort)
        native=tuple(range(1,c['native_depth']+1));assert [b['D'] for b in rec['branches']]==c['extra_depths']
        for b in rec['branches']:
            arms=b['arms']; counts['branches']+=1
            for key,a in arms.items():
                z,h=simulate(xs,w,native,native,b['D'],key[1]=='1',key[0]=='1');assert check(z,a['vectors'],tol) and check(h,a['final'],tol);counts['independent']+=1
            same=lambda a,b:check(arms[a]['vectors'],arms[b]['vectors'],tol) and check(arms[a]['final'],arms[b]['final'],tol)
            counts['read_only_equal']+=same('00','01');diff=not same('10','11');counts['overwrite_diff']+=diff;overwrite_total+=diff
        assert naive_total>0 and overwrite_total>0
    counts['gates_pass']=counts['class_false']==0 and counts['class_missed']==0 and counts['read_only_equal']==counts['branches'] and counts['corrupt_rejected']
    Path(out).write_text(json.dumps(counts,indent=2));assert counts['gates_pass']
if __name__=='__main__':main(*sys.argv[1:])
