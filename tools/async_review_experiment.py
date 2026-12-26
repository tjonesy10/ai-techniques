"""X129: fixed-budget asynchronous noisy review of real annotated source fixtures."""
import argparse
import json
import sys
import subprocess
import resource
import time
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from runtime import async_review as auth
from runtime import evidence_board as board
from evidence_review_board import PREP,SCORES,MODEL,load,fixtures,calibrate,scope,sha,bin_

def integer(*parts):return int(sha(':'.join(map(str,parts)))[:16],16)
def unit(*parts):return integer(*parts)/2**64
def simulate(seed,noise,r,group):
    args=(seed,r['case'],r['revision']);y=r['true']
    if noise=='correlated' and unit('shared',*args)<.1:
        return (y+1+integer('shared-direction',*args)%2)%3
    p=.15 if noise=='independent' else 1/18
    return (y+1+integer('direction',*args,group)%2)%3 if unit('error',*args,group)<p else y
def chosen(bank,stage,priority,required):
    available=[r for r in bank if r['verified']];cap=len(available)//3
    ordered=sorted(available,key=lambda r:(-priority[f"{r['pred']}:{bin_(r['confidence'])}"],sha(r['case']+':'+str(stage))))
    queue=[(r,g) for r in ordered for g in ('A','B')[:required]][:cap]
    return cap,queue,ordered
def run_one(out,bank,priority,seed,noise,delay,required):
    name=f'{seed}-{noise}-{delay}-{required}';path=out/(name+'.db');auth.initialize(path);trace=[];stages={};late=[];counts=Counter()
    def emit(e,id_=None):
        if id_ is None:id_=f'e{len(trace):06d}'
        result=auth.dispatch(path,id_,e);trace.append([id_,e,result]);return id_,result
    def complete(e):
        i,r=emit(e);emit(e,i);emit(e)
        emit(e|{'verdict':(e['verdict']+1)%3})
        counts['delivered']+=1;counts['stale']+=r['outcome']=='stale-result';counts[r['outcome']]+=1
    def observations(stage):
        for r in bank[stage]:
            e=dict(op='observe',**scope(r),claim=r['claim'],observed=r['observed'])
            emit(e)
            if r['status'] in (0,1):emit(e|{'observed':r['expected']})
            if r['verified']:
                emit(dict(op='propose',**scope(r),model=MODEL,receipt=SCORES,verdict=r['pred'],confidence=r['confidence']))
            else:emit(dict(op='request',**scope(r)))
    for stage in (1,2):
        observations(stage)
        if stage==2:
            for e in late:complete(e)
        cap,q,ordered=chosen(bank[stage],stage,priority,required);emit(dict(op='configure',stage=stage,cap=cap,required=required))
        deliver=[]
        for r,group in q:
            ticket=sha(f"{r['case']}:{stage}:{group}")
            e=dict(op='assign',**scope(r),ticket=ticket,group=group)
            i,result=emit(e);assert result['outcome']=='assigned'
            emit(e,i);emit(e|{'ticket':ticket+'-duplicate'})
            y=simulate(seed,noise,r,group);counts['tickets']+=1;counts['errors']+=y!=r['true']
            item=e|{'op':'result','verdict':y}
            if delay=='delayed' and stage==1 and unit('delay',seed,r['case'],stage,group)<.25:
                late.append(item);counts['delayed']+=1
            else:deliver.append(item)
        used={r['case'] for r,g in q};r=next(r for r in ordered if r['case'] not in used)
        e=dict(op='assign',**scope(r),ticket=sha(f"{r['case']}:{stage}:A"),group='A')
        assert emit(e)[1]['outcome']=='dispatch-exhausted'
        for e in deliver:complete(e)
        stages[str(stage)]=board.projection(path)
    tables=auth.snapshot(path)
    summaries={}
    for stage,projection in stages.items():
        gold={r['case']:r['true'] for r in bank[int(stage)]};m=Counter()
        for row in projection:
            m[row[-1]]+=1
            if row[-1]=='published':
                bad=row[8]!=gold[row[0]];m['wrong']+=bad;m['correct']+=not bad;m['false_nei']+=gold[row[0]]==2
        summaries[stage]=dict(m)
    receipt={'seed':seed,'noise':noise,'delay':delay,'required':required,'trace':trace,'stages':stages,'tables':tables,'outcomes':dict(counts),'metrics':summaries}
    (out/(name+'.json')).write_text(board.canonical(receipt)+'\n')
    return name,{'seconds':0,'db_bytes':path.stat().st_size}
def crash_trials(out):
    tests=[]
    for op in ('assign','result'):
        for fault,code in [('before',73),('after',74)]:
            for n in range(3):
                path=out/f'crash-{op}-{fault}-{n}.db';auth.initialize(path)
                s=dict(case='c',goal=1,revision=1,expected='a'*64)
                auth.dispatch(path,'observe',dict(op='observe',**s,claim='b'*64,observed=s['expected']))
                auth.dispatch(path,'configure',dict(op='configure',stage=1,cap=2,required=2))
                a=dict(op='assign',**s,ticket='a',group='A');b=dict(op='assign',**s,ticket='b',group='B')
                auth.dispatch(path,'A',a)
                if op=='result':
                    auth.dispatch(path,'B',b);auth.dispatch(path,'VA',a|{'op':'result','verdict':1})
                e=b if op=='assign' else b|{'op':'result','verdict':1}
                child=subprocess.run([sys.executable,__file__,'crash',str(path),json.dumps(e),fault],capture_output=True)
                assert child.returncode==code
                prior=auth.snapshot(path);first=auth.dispatch(path,'step',e);again=auth.dispatch(path,'step',e)
                tests.append(dict(op=op,fault=fault,n=n,exit=code,before=prior,first=first,again=again,final=auth.snapshot(path)))
    return tests
def main(prep,scores,out):
    start=time.perf_counter();cpu=time.process_time();out.mkdir(parents=True,exist_ok=False)
    p=load(prep,PREP);sc=load(scores,SCORES);bank=fixtures(p,sc);priority=calibrate(sc['fp32']['rows']['cal']);timing={}
    for seed in range(8):
        for noise in ('independent','correlated'):
            for delay in ('timely','delayed'):
                for required in (1,2):
                    t=time.perf_counter();name,cost=run_one(out,bank,priority,seed,noise,delay,required);cost['seconds']=time.perf_counter()-t;timing[name]=cost
    (out/'crashes.json').write_text(board.canonical(crash_trials(out))+'\n')
    (out/'timing.json').write_text(json.dumps({'arms':timing,'wall_s':time.perf_counter()-start,'parent_cpu_s':time.process_time()-cpu,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='command',required=True);r=s.add_parser('run');r.add_argument('prepared',type=Path);r.add_argument('scores',type=Path);r.add_argument('out',type=Path);c=s.add_parser('crash');c.add_argument('db');c.add_argument('event');c.add_argument('point');z=p.parse_args()
    if z.command=='run':main(z.prepared,z.scores,z.out)
    else:auth.dispatch(z.db,'step',json.loads(z.event),z.point)
