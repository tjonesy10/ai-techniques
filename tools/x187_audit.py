"""Independent temporal simulator, set grammar, likelihood and decision audit."""
import argparse,collections,copy,gzip,hashlib,itertools,json,math,pathlib,random,resource,time
import numpy as np
from .x186_audit import (sha,canon,mask,grammar,world,likelihood,normalized,all_score,close,observe,check_checkpoint,add,empty)
SEEDS=range(18700,18764);POLICIES=('hazard-passive','hazard-none','hazard-periodic','hazard-value','hazard-sentinel','check-all')
E=.125;F=.01;H=1/32;C=.2
def choose(T,w,state,policy,tick):
    if policy=='hazard-passive':return state
    if policy=='hazard-none':return None
    if policy=='hazard-periodic':return state if tick%4==0 else None
    if policy=='hazard-sentinel' and tick%8==0:return state
    p=float(T[state]@w)
    risk=0.
    for label in (0,1):
        weights=w*likelihood(T,[state,label,0]);mass=weights.sum()
        risk+=min(float(T[state]@(weights/mass)),C)*mass
    return state if round(min(p,C)-risk,12)>=.02 else None
def verify(data,mut=None,stop_first=False):
    rules,T=grammar();assert data['hypotheses']==len(rules) and data['grammar_sha256']==sha(np.array([mask(s) for s in rules],dtype=np.uint32).tobytes()) and data['matrix_bytes']==T.nbytes and data['belief_vector_bytes']==T.shape[1]*8
    assert len(data['worlds'])==64 and len(data['rows'])==64*96*6 and len(data['checkpoints'])==64*6*2
    groups=collections.defaultdict(empty);ridx=0;cidx=0;max_checkpoint=collections.defaultdict(int)
    for i,seed in enumerate(SEEDS):
        wd,truth,noise=world(seed);assert wd==data['worlds'][i]
        for policy in POLICIES:
            events=[list(e) for e in wd['initial']];z=all_score(T,events);w=normalized(z);stale=int(np.argmax(w))
            for tick,state in enumerate(wd['tasks']):
                row=data['rows'][ridx];ridx+=1;actual=int(state in truth[tick]);probe=obs=prob=before=None
                if policy=='check-all':check=1
                else:
                    w=(1-H)*w+H/len(w);w/=w.sum()
                    before=float(T[state]@w);probe=choose(T,w,state,policy,tick)
                    if probe is not None:
                        obs=int(probe in truth[tick])^int(noise[tick,probe]);events,z,w=observe(T,policy,[probe,obs,0],events,z,w)
                    prob=float(T[state]@w);check=int(round(prob,12)>=C)
                final=actual if check else 0
                if check:events,z,w=observe(T,policy,[state,actual,1],events,z,w)
                assert (row['seed'],row['tick'],row['policy'],row['state'],row['query'],row['diagnostic'],row['checked'],row['authority_label'],row['final'],row['true'])==(seed,tick,policy,state,probe,obs,check,actual if check else None,final,actual)
                assert close(row['before'],before) and close(row['prob'],prob)
                post=any(0<=tick-at<8 for at,_ in wd['phases'][1:])
                for k in (policy,f'{policy}/regime{wd["regime"]}/noise{wd["noise_numerator"]}',f'{policy}/'+('postchange8' if post else 'other')):add(groups[k],row,prob)
                if tick in (31,63):
                    ck=data['checkpoints'][cidx];cidx+=1;check_checkpoint(ck,seed,tick,policy,events,z,w,stale);max_checkpoint[policy]=max(max_checkpoint[policy],ck['bytes'])
                if stop_first and ridx>100:raise RuntimeError('control was not rejected in early rows')
    assert ridx==len(data['rows']) and cidx==len(data['checkpoints'])
    for k,v in groups.items():
        v['accuracy']=v['correct']/v['n'];v['check_fraction']=v['checks']/v['n'];v['brier']=v['brier_sum']/v['brier_n'] if v['brier_n'] else None
        if v['diagnostics']:
            v['break_even_cost_only_probe_per_check']=(v['n']-v['checks'])/v['diagnostics']
            v['break_even_correct_yield_probe_per_check']=(v['correct']-v['checks'])/v['diagnostics']
        else:v['break_even_cost_only_probe_per_check']=None;v['break_even_correct_yield_probe_per_check']=None
    for group in groups.values():
        group['modeled_cost_per_correct']={str(r):(group['checks']+r*group['diagnostics'])/group['correct'] for r in (.1,.25,.5)}
    a=groups['hazard-sentinel'];b=groups['hazard-passive']
    gates=dict(accuracy=a['accuracy']>=.95,zero_invalid=a['invalid']==0,check_budget=a['check_fraction']<=.65,probe_budget=a['diagnostics']<=.5*a['n'],noninferiority=a['accuracy']>=b['accuracy']-.005,cost_gate=sum(a['modeled_cost_per_correct'][r]<b['modeled_cost_per_correct'][r] for r in a['modeled_cost_per_correct'])>=2)
    return dict(groups=dict(groups),gates=gates,gate_pass=all(gates.values()),rows=ridx,checkpoints=cidx,max_checkpoint_bytes=dict(max_checkpoint),hypotheses=len(rules),matrix_bytes=T.nbytes,belief_bytes=T.shape[1]*8)
def controls(data):
    n=0
    # Lightweight changes to only the challenged entry, restore after each test.
    for section,index,key,value in [('worlds',0,'noise_numerator',99),('rows',0,'true',-1),('rows',0,'query',99),('rows',0,'prob',-1),('rows',0,'authority_label',-1),('checkpoints',0,'sha256','x')]:
        target=data[section][index];old=target[key];target[key]=value
        try:verify(data,stop_first=True)
        except AssertionError:n+=1
        else:raise AssertionError('control accepted')
        finally:target[key]=old
    assert n==6;return n
def main():
    p=argparse.ArgumentParser();p.add_argument('receipt',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();st=time.perf_counter();data=json.loads(gzip.decompress(a.receipt.read_bytes()));result=verify(data);result['corruptions_rejected']=controls(data);result['receipt_sha256']=sha(a.receipt.read_bytes());result['audit_s']=time.perf_counter()-st;result['peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;assert result['audit_s']<120 and result['peak_rss_kib']<1024**2;a.out.write_text(json.dumps(result,indent=2)+'\n');print(result['gates'])
if __name__=='__main__':main()
