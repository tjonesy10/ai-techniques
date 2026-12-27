"""Post-hoc complete diagnostic after preregistered audit exits at first failed gate."""
import itertools,json,sys
from pathlib import Path
from tools.x379_looped_kv import fixture
from tools.x379_looped_kv_audit import simulate,check
import numpy as np

def main(config,report,out):
    c=json.load(open(config));rows=json.load(open(report));tol=c['tolerance']
    counts=dict(policies=0,pairs=0,class_false=0,class_missed=0,naive_false=0,independent_replays=0,read_only_equal=0,overwrite_diff=0,branches=0,corrupt_rejected=False,per_seed={})
    for rec in rows:
        xs,w=fixture(rec['seed'],c['tokens'],c['dim']);seed_stats=[]
        for d in rec['depths']:
            cohort=d['rows'];stats=dict(depth=d['R'],class_false=0,class_missed=0,naive_false=0,pairs=0)
            assert d['classes']==2*d['R']-3 and len(cohort)==2**d['R']-d['R']-1
            for a in cohort:
                z,h=simulate(xs,w,a['slots'],a['reads']);assert check(z,a['vectors'],tol) and check(h,a['final'],tol)
                if not counts['corrupt_rejected']:
                    changed=np.array(a['vectors']);changed[0]+=.01;counts['corrupt_rejected']=not check(z,changed,tol)
                counts['independent_replays']+=1;counts['policies']+=1
            for a,b in itertools.combinations(cohort,2):
                same=check(a['vectors'],b['vectors'],tol);slots=a['slots']==b['slots'];key=slots and a['reads'][:max(a['slots'])]==b['reads'][:max(b['slots'])]
                stats['class_false']+=key and not same;stats['class_missed']+=not key and same;stats['naive_false']+=slots and not same;stats['pairs']+=1
            assert [stats[k] for k in ['class_false','class_missed','naive_false','pairs']]==[d[k] for k in ['bad','miss','naive','pairs']]
            for k in ['class_false','class_missed','naive_false','pairs']:counts[k]+=stats[k]
            seed_stats.append(stats)
        native=tuple(range(1,c['native_depth']+1))
        for b in rec['branches']:
            arms=b['arms'];counts['branches']+=1
            for key,a in arms.items():
                z,h=simulate(xs,w,native,native,b['D'],key[1]=='1',key[0]=='1');assert check(z,a['vectors'],tol) and check(h,a['final'],tol);counts['independent_replays']+=1
            same=lambda a,b:check(arms[a]['vectors'],arms[b]['vectors'],tol) and check(arms[a]['final'],arms[b]['final'],tol)
            counts['read_only_equal']+=same('00','01');counts['overwrite_diff']+=not same('10','11')
        counts['per_seed'][str(rec['seed'])]=seed_stats
    counts['registered_gate_pass']=False
    counts['diagnosis']='One attention layer writes K,V before reading same-pass history; no later layer within that pass can carry its changed read into a saved write. Through-last-pass key is conservative but overpartitions.'
    Path(out).write_text(json.dumps(counts,indent=2)+'\n')
if __name__=='__main__':main(*sys.argv[1:])
