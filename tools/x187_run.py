"""X187: fixed value-gated diagnostic selection, reusing X186 simulator and belief."""
import argparse,gzip,hashlib,json,math,pathlib,random,resource,time
import numpy as np
from .robust_world_model import families
from .x186_run import Model, world, label, canon
SEEDS=range(18700,18764);EPS=.125;CUT=.20
POLICIES=('hazard-passive','hazard-none','hazard-periodic','hazard-value','hazard-sentinel','check-all')
def use_probe(kind,tick,p):
    if kind=='hazard-passive':return True
    if kind=='hazard-none':return False
    if kind=='hazard-periodic':return tick%4==0
    if kind=='hazard-sentinel' and tick%8==0:return True
    y=EPS+(1-2*EPS)*p
    risk=min((1-EPS)*p,CUT*y)+min(EPS*p,CUT*(1-y))
    return round(min(p,CUT)-risk,12)>=.02
def run(out,timing):
    start=time.perf_counter();masks=families()[1];T=np.array([[label(m,s) for s in range(32)] for m in masks],dtype=np.float64);worlds=[];rows=[];checkpoints=[];policy_times={p:0. for p in POLICIES}
    for seed in SEEDS:
        worlddata,truth,noise=world(seed);worlds.append(worlddata)
        for kind in POLICIES:
            st=time.perf_counter();model=Model(kind,T,worlddata['initial'])
            for tick,state in enumerate(worlddata['tasks']):
                assert time.perf_counter()-start<120 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<1024**2
                current=truth[tick];actual=label(current,state);probe=None;obs=None;before=None;prob=None
                if kind=='check-all':check=1
                else:
                    model.advance();before=float(model.w@T[:,state])
                    if use_probe(kind,tick,before):
                        probe=state;obs=label(current,probe)^noise[tick][probe];model.observe([probe,obs,0])
                    prob=float(model.w@T[:,state]);check=int(round(prob,12)>=CUT)
                final=actual if check else 0
                if check:model.observe([state,actual,1])
                row=dict(seed=seed,tick=tick,policy=kind,state=state,query=probe,diagnostic=obs,before=before,prob=prob,checked=check,authority_label=actual if check else None,final=final,true=actual)
                rows.append(row)
                if tick in (31,63):checkpoints.append(dict(seed=seed,tick=tick,policy=kind,**model.checkpoint()))
            policy_times[kind]+=time.perf_counter()-st
    data=dict(worlds=worlds,rows=rows,checkpoints=checkpoints,grammar_sha256=hashlib.sha256(np.array(masks,dtype=np.uint32).tobytes()).hexdigest(),hypotheses=len(masks),matrix_bytes=T.nbytes,belief_vector_bytes=T.shape[0]*8)
    out.write_bytes(gzip.compress(canon(data).encode(),mtime=0));timing.write_text(json.dumps(dict(wall_s=time.perf_counter()-start,policy_s=policy_times,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,rows=len(rows)),indent=2)+'\n');print('rows',len(rows),'checkpoints',len(checkpoints))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=pathlib.Path);p.add_argument('timing',type=pathlib.Path);a=p.parse_args();run(a.out,a.timing)
