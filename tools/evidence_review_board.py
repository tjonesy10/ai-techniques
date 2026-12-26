"""Replay genuine X127 source/value receipts through the versioned local board."""
import argparse
import hashlib
import json
import resource
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from runtime import evidence_board as board

PREP="bb2e0386890b21f51f15cdfc81d847755ccef8407ad0acdea30c9ca4514241ad"
SCORES="f3e572204a30c5ee28fa81778ef15ac0bf1607e284ba2192a37eb66640e1896c"
MODEL="807d33fffefd95ad60e2a91f54eed50a92aa53c077945a6842bb587a49a3fdf3"
LABELS=("REFUTES","SUPPORTS","NOT ENOUGH INFO")
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def load(path,pin):
    blob=path.read_bytes();assert hashlib.sha256(blob).hexdigest()==pin
    return json.loads(blob)
def gid(p):
    return sha(json.dumps([p[0]['page'],p[0]['case_id'],p[0]['claim']],ensure_ascii=False,separators=(',',':')))
def bin_(confidence):
    return 0 if confidence<.75 else 1 if confidence<.90 else 2
def calibrate(rows):
    buckets={}
    for r in rows:
        for k in [(r['pred'],bin_(r['confidence'])),(r['pred'],None)]:
            n,g=buckets.get(k,(0,0));buckets[k]=(n+1,g+(r['true']!=2))
    out={}
    for pred in range(3):
        for b in range(3):
            n,g=buckets.get((pred,b),(0,0))
            if n<10:n,g=buckets.get((pred,None),(0,0))
            out[f'{pred}:{b}']=(g+1)/(n+2)
    return out
def fixtures(prep,scores):
    sc={(r['id'],r['i']):r for r in scores['fp32']['rows']['test'] if r['auth']}
    bank={1:[],2:[]}
    for p in prep['groups']['test']:
        if p[0]['availability']!='verified':continue
        case=gid(p);indices=sorted(range(len(p)),key=lambda i:sha(case+p[i]['expected_hash']))
        for stage in (1,2):
            i=indices[(stage-1)%len(indices)];row=p[i];r=sc[(case,i)]
            expected=sha(row['evidence']);assert expected==row['expected_hash']==r['expected_hash'] and LABELS[r['true']]==row['label']
            status=int(sha(case+':'+str(stage)),16)%8
            observed=None if status in (0,2) else sha(row['evidence']+'!') if status in (1,3) else expected
            g=1+int(stage==2 and int(case,16)%4==0)
            bank[stage].append(dict(case=case,goal=g,revision=stage,claim=sha(row['claim']),expected=expected,observed=observed,status=status,verified=status not in (2,3),true=r['true'],pred=r['pred'],confidence=r['confidence']))
    return {k:sorted(v,key=lambda r:r['case']) for k,v in bank.items()}
def scope(r):return {k:r[k] for k in ('case','goal','revision','expected')}
def review(r):return dict(op='review',**scope(r),stage=r['revision'],verdict=r['true'],reviewer='annotation-oracle')
def events_stage(path,stage,bank,old,policy,priority,trace):
    def done(event):
        eid=f'e{len(trace):06d}';result=board.dispatch(path,eid,event);trace.append([eid,event,result]);return eid
    def replay(eid,event=None):
        prior=next(e for i,e,_ in trace if i==eid)
        new=prior if event is None else event;result=board.dispatch(path,eid,new);trace.append([eid,new,result])
    for r in bank:
        obs=dict(op='observe',**scope(r),claim=r['claim'],observed=r['observed'])
        done(obs)
        if r['status'] in (0,1):done(obs|{'observed':r['expected']})
        if not r['verified']:
            e=dict(op='request',**scope(r));eid=done(e);done(e);replay(eid)
        if r['verified']:
            done(dict(op='propose',**scope(r),model=MODEL,receipt=SCORES,verdict=r['pred'],confidence=r['confidence']))
    available=[r for r in bank if r['verified']];cap=len(available)//3
    done({'op':'budget','stage':stage,'cap':cap})
    if stage==2:
        for r in old:
            done(review(r));done(dict(op='publish',**scope(r)))
        prior=[(i,e) for i,e,z in trace if e['op'] in ('review','publish') and e['revision']==1 and z['outcome'] in ('reviewed','published') and not z['replay']]
        # The new stale events above are ineligible because their result is stale.
        for i,e in prior:replay(i)
    random=lambda r:sha(r['case']+':'+str(stage))
    key=random if policy=='hash' else lambda r:(-priority[f"{r['pred']}:{bin_(r['confidence'])}"],random(r))
    ordered=sorted(available,key=key)
    selected=ordered[:cap]
    for r in selected:
        e=review(r);done(e);done(e)
    if len(ordered)>cap:done(review(ordered[cap]))
    for r in bank:
        e=dict(op='publish',**scope(r));done(e);done(e)
    # collision with a known event, changing payload to a distinct logical operation, no effect
    first_id,first_event,_=trace[0];replay(first_id,first_event|{'op':'invalid-op'})
    projection=board.projection(path)
    metrics=Counter()
    for row,r in zip(projection,bank):
        assert row[0]==r['case'];metrics['cases']+=1;metrics['available']+=r['verified']
        metrics[row[-1]]+=1
        if row[-1]=='published':
            metrics['correct_release']+=row[8]==r['true'] and r['true']!=2
            metrics['wrong_release']+=row[8]!=r['true'] or r['true']==2
        if r['verified'] and r['pred']!=2:
            metrics['forced_releases']+=1;metrics['forced_correct']+=r['pred']==r['true'];metrics['forced_wrong']+=r['pred']!=r['true'];metrics['forced_nei']+=r['true']==2
    return {'selection':[r['case'] for r in selected],'cap':cap,'metrics':dict(metrics),'projection':projection}
def crash_trials(out):
    checks=[]
    for op in ('review','publish'):
        for fault,code in [('before',73),('after',74)]:
            for n in range(3):
                path=out/f'crash-{op}-{fault}-{n}.db';board.initialize(path)
                s={'case':'trial','goal':1,'revision':1,'expected':'a'*64}
                board.dispatch(path,'observe',dict(op='observe',**s,claim='b'*64,observed=s['expected']))
                board.dispatch(path,'budget',{'op':'budget','stage':1,'cap':1})
                rv=dict(op='review',**s,stage=1,verdict=1,reviewer='annotation-oracle')
                pub=dict(op='publish',**s)
                if op=='publish':board.dispatch(path,'review',rv)
                event=rv if op=='review' else pub
                child=subprocess.run([sys.executable,__file__,'crash',str(path),'step',json.dumps(event),fault],check=False,capture_output=True)
                assert child.returncode==code
                before=board.dump(path)
                first=board.dispatch(path,'step',event);again=board.dispatch(path,'step',event);final=board.dump(path)
                checks.append({'op':op,'fault':fault,'n':n,'exit':code,'before':before,'first':first,'again':again,'final':final})
    return checks
def main(prep_path,scores_path,out):
    out.mkdir(exist_ok=True,parents=True);start=time.perf_counter();cpu=time.process_time()
    p=load(prep_path,PREP);s=load(scores_path,SCORES);bank=fixtures(p,s);priority=calibrate(s['fp32']['rows']['cal']);results={}
    timing={}
    for policy in ('hash','rank'):
        st=time.perf_counter();path=out/f'{policy}.db';assert not path.exists();board.initialize(path);trace=[];stages={}
        for stage in (1,2):
            stages[str(stage)]=events_stage(path,stage,bank[stage],bank.get(stage-1,[]),policy,priority,trace)
        results[policy]={'stages':stages,'events':trace,'tables':board.dump(path)}
        timing[policy]={'seconds':time.perf_counter()-st,'db_bytes':path.stat().st_size}
    res={'priority':priority,'policies':results,'crashes':crash_trials(out)}
    (out/'receipt.json').write_text(board.canonical(res)+'\n')
    (out/'timing.json').write_text(json.dumps({'policies':timing,'wall_s':time.perf_counter()-start,'process_cpu_s':time.process_time()-cpu,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True);r=sp.add_parser('run');r.add_argument('prepared',type=Path);r.add_argument('scores',type=Path);r.add_argument('output',type=Path)
    c=sp.add_parser('crash');c.add_argument('db');c.add_argument('id');c.add_argument('event');c.add_argument('point')
    z=p.parse_args()
    if z.cmd=='run':main(z.prepared,z.scores,z.output)
    else:board.dispatch(z.db,z.id,json.loads(z.event),z.point)
