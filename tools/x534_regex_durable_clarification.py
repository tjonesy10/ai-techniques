"""Retrospective candidate repair and durable, revision-bound evidence audit."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import resource
import subprocess
import sys
import tempfile
import time
from runtime.clarification_ledger import Ledger,sign
from tools import x533_regex_diverse_bank as source
from tools import x532_regex_falsification as old
from tools.x530_regex_clarification import prepare
from tools.x528_regex_semantic import compile_regex,accepts,witness

KEY=b'public-fixture-key-not-for-production'
DIGEST='297a37899bafd88d5a2b5cdc5e089b342000309df3e055ce8b1c62d24bbbc271'

def persist(db,scope,rev,w,label,**kw):
    return db.record(scope,rev,w,label,sign(KEY,scope,rev,w,label),**kw)

def expand(family,probes,prior,oracle):
    history=list(prior)
    ids=old.replay(family,history)
    added=[]
    boundary=None
    challenge_index=0
    for _ in range(6):
        if not ids:
            break
        used={w for w,_ in history}
        if len(ids)>1:
            def minority(w):
                n=sum(accepts(family[i][1],w) for i in ids)
                return min(n,len(ids)-n)
            options=[w for w in probes if w not in used and minority(w)]
            if not options:
                break
            w=max(options,key=minority)
        else:
            cand=family[ids[0]]
            if boundary is None:
                boundary=old.challenge_words(cand,probes,'boundary')
            options=[w for w in boundary if w not in used]
            if not options:
                break
            desired=challenge_index%2==0
            challenge_index+=1
            w=next((w for w in options if accepts(cand[1],w)==desired),options[0])
        answer=oracle(w);added.append((w,answer));history.append((w,answer))
        ids=tuple(i for i in ids if accepts(family[i][1],w)==answer)
    return ids,added

def outcome(family,ids,correct,ref,audit):
    if not ids:
        return 'empty'
    if len(ids)>1:
        return 'multiple'
    if ids[0] in correct:
        return 'correct'
    audit['wrong_witnesses']+=witness(family[ids[0]][1],ref) is not None
    audit['errors']+=witness(family[ids[0]][1],ref) is None
    return 'wrong'

def evaluate(rows,gold,path,reverse=False):
    c=defaultdict(Counter);audit=Counter();times=Counter();receipts=[]
    db=Ledger(path,KEY)
    for i,v,items in reversed(rows) if reverse else rows:
        scope=f'{i}:{v}'
        t=time.process_time()
        family,probes,invalid,products,short,errors=prepare(items)
        rbank,rprobes,inv,rprod,rshort,rerr=prepare(items[:10])
        audit.update({'pair_products':products+rprod,'short_pairs':short+rshort,'errors':errors+invalid+inv+rerr})
        target,sig=gold[i];ref=compile_regex(target);correct=set()
        for j,(r,d,s) in enumerate(family):
            w=witness(d,ref);audit['reference_products']+=1
            audit['errors']+=(w is None)!=(s==sig)
            if w is None:
                correct.add(j)
            elif len(w)<=12:
                audit['short_reference']+=1
                audit['errors']+=bool(re.fullmatch(r,w))!=accepts(d,w) or bool(re.fullmatch(target,w))!=accepts(ref,w)
        def oracle(w):
            a=accepts(ref,w);audit['oracle_labels']+=1
            if len(w)<=12:
                audit['short_oracle']+=1
                audit['errors']+=a!=bool(re.fullmatch(target,w))
            return a
        base=old.balanced(rbank,rprobes,oracle)
        init_ids,init=old.challenge(rbank,rprobes,base,oracle,'boundary')
        audit['errors']+=old.replay(rbank,init)!=init_ids
        initial=outcome(rbank,init_ids,correct,ref,audit)
        c[f'{v}:initial'].update({initial:1,'episodes':1,'labels':len(init)})
        times['initial_and_audit']+=time.process_time()-t
        t=time.process_time()
        assert db.advance(scope,0,1)
        for w,a in init:
            assert persist(db,scope,1,w,a)=='stored'
        db.close()
        db=Ledger(path,KEY)
        retained=db.current(scope,1)
        audit['history_errors']+=retained!=init
        times['durable_initial']+=time.process_time()-t
        for name,prior in [('cold',[]),('warm',retained)]:
            t=time.process_time()
            ids,added=expand(family,probes,prior,oracle)
            audit['replay_errors']+=old.replay(family,prior+added)!=ids
            audit['budget_errors']+=len(added)>6 or len({w for w,_ in prior+added})!=len(prior+added)
            label=outcome(family,ids,correct,ref,audit)
            repeats=len({w for w,_ in init}&{w for w,_ in added})
            c[f'{v}:{name}'].update({'episodes':1,label:1,'new_labels':len(added),'repeated_labels':repeats,'pool_present':bool(correct)})
            if name=='warm':
                for w,a in added:
                    assert persist(db,scope,1,w,a)=='stored'
                audit['history_errors']+=db.current(scope,1)!=prior+added
            receipts.append((i,v,name,init,ids,added,label))
            times[name]+=time.process_time()-t
    db.close()
    return {k:dict(v) for k,v in sorted(c.items())},dict(audit),sorted(receipts),dict(times),path.stat().st_size

def crash_child(path,scope,rev,label,phase):
    db=Ledger(path,KEY);persist(db,scope,rev,'a',label,crash=phase)
    raise AssertionError('no exit')

def crash_test(path,reverse=False):
    c=Counter();trace=[]
    for n in sorted(range(24),reverse=reverse):
        scope=f'crash{n}'
        db=Ledger(path,KEY);assert db.advance(scope,0,1);db.close()
        for rev,label,phase,code in [(1,True,'before',77),(2,False,'after',93)]:
            p=subprocess.run([sys.executable,'-m','tools.x534_regex_durable_clarification','child',str(path),scope,str(rev),str(int(label)),phase],capture_output=True,timeout=15)
            assert p.returncode==code,(p.returncode,p.stderr)
            c['exits']+=1
            db=Ledger(path,KEY)
            assert db.current(scope,rev)==([] if phase=='before' else [('a',label)])
            assert persist(db,scope,rev,'a',label)==('stored' if phase=='before' else 'replay')
            assert db.current(scope,rev)==[('a',label)]
            c['recovered']+=1
            if rev==1:
                assert db.advance(scope,1,2);db.close();continue
            mac=sign(KEY,scope,2,'a',False)
            for s,r,w,a,m in [(scope+'x',2,'a',False,mac),(scope,1,'a',False,mac),
                              (scope,2,'b',False,mac),(scope,2,'a',True,mac),
                              (scope,1,'a',True,sign(KEY,scope,1,'a',True)),
                              (scope,2,'a',True,sign(KEY,scope,2,'a',True))]:
                assert db.record(s,r,w,a,m)=='held';c['held']+=1
            assert not db.advance(scope,1,2);c['stale_cas']+=1
            assert db.current(scope,1) is None
            assert db.history(scope,1)==[('a',True)] and db.current(scope,2)==[('a',False)]
            c['stale_unscoped_wrong']+=1
            trace.append((scope,db.history(scope,1),db.current(scope,2)))
            db.close()
    return dict(c),sorted(trace),path.stat().st_size

def main(root,out):
    started=datetime.now(timezone.utc).isoformat();cpu=time.process_time();wall=time.perf_counter()
    dev,selected,ds=source.partition(root);part=time.process_time()-cpu
    queries=[(i,v,t) for i,h,s,_,_ in selected for v,t in enumerate((h,s))]
    t=time.process_time();rows,_=source.candidates([x[:4] for x in dev],queries);prop=time.process_time()-t
    pool_digest=source.previous.digest(rows);assert pool_digest==DIGEST
    gold={i:(t,sig) for i,_,_,t,sig in selected}
    ru0=resource.getrusage(resource.RUSAGE_CHILDREN)
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)
        t=time.process_time();a=evaluate(rows,gold,p/'first.db');first=time.process_time()-t
        t=time.process_time();b=evaluate(rows,gold,p/'reverse.db',True);reverse=time.process_time()-t
        ca=crash_test(p/'crash-first.db');cb=crash_test(p/'crash-reverse.db',True)
    ru1=resource.getrusage(resource.RUSAGE_CHILDREN)
    child_cpu=ru1.ru_utime+ru1.ru_stime-ru0.ru_utime-ru0.ru_stime
    metrics,audit,trace,times,db_bytes=a
    init_match=[metrics['0:initial'].get('correct'),metrics['0:initial'].get('wrong'),metrics['1:initial'].get('correct'),metrics['1:initial'].get('wrong')]==[46,12,57,8]
    adopt=[]
    for v in (0,1):
        cold,warm=(metrics[f'{v}:{m}'] for m in ('cold','warm'))
        adopt.append(warm.get('correct',0)>=cold.get('correct',0) and warm.get('wrong',0)<=cold.get('wrong',0) and 10*warm['new_labels']<=9*cold['new_labels'])
    elapsed=time.perf_counter()-wall
    result=dict(started_at=started,completed_at=datetime.now(timezone.utc).isoformat(),partition_digest=ds,pool_digest=pool_digest,
      selected_classes=len(selected),metrics=metrics,audit=audit,crash=ca[0],
      receipt_digest=source.previous.digest([trace,ca[1]]),reverse_digest=source.previous.digest([b[2],cb[1]]),
      initial_match=init_match,adoption_by_view=adopt,db_bytes=db_bytes,reverse_db_bytes=b[4],crash_db_bytes=ca[2],
      partition_cpu_s=part,proposal_cpu_s=prop,first_eval_cpu_s=first,reverse_eval_cpu_s=reverse,first_policy_cpu=times,reverse_policy_cpu=b[3],
      child_cpu_s=child_cpu,parent_cpu_s=time.process_time()-cpu,total_cpu_s=time.process_time()-cpu+child_cpu,total_wall_s=elapsed,
      gates=[ds==source.EXPECTED and pool_digest==DIGEST and len(rows)==144,
             not audit['errors'] and not audit['replay_errors'] and not audit['budget_errors'],
             not audit['history_errors'],ca[0]==cb[0] and ca[0]==dict(exits=48,recovered=48,held=144,stale_cas=24,stale_unscoped_wrong=24),
             a[:3]==b[:3] and ca[:2]==cb[:2] and init_match,elapsed<=600])
    out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':
    if sys.argv[1]=='child':
        crash_child(Path(sys.argv[2]),sys.argv[3],int(sys.argv[4]),bool(int(sys.argv[5])),sys.argv[6])
    else:
        p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);args=p.parse_args();main(args.source,args.out)
