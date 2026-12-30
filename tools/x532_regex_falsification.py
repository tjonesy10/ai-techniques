"""Bounded candidate-only challenge; source regex is an offline oracle."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import time
from tools import x527_regex_split as source
from tools import x529_regex_proposals as previous
from tools.x530_regex_clarification import prepare
from tools.x528_regex_semantic import compile_regex, signature, witness, accepts, Unsupported
EXPECTED = previous.EXPECTED
BUDGET = 6

def partition(path):
    data=source.read_source(path/'datasets')
    sigs, rejected = {}, {}
    for t in sorted({r[2] for r in data if source.eligible(r[2])}):
        try:
            sigs[t]=signature(compile_regex(t))
        except Unsupported as e:
            rejected[t]=str(e)
    parent=source.grouped(data,range(len(data)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    seen={}
    for i,r in enumerate(data):
        if r[2] in sigs:
            j=seen.setdefault(sigs[r[2]],i)
            a,b=root(i),root(j)
            parent[max(a,b)]=min(a,b)
    semantic=[root(i) for i in range(len(data))]
    actual=sha256(json.dumps([semantic,sorted(sigs.items()),sorted(rejected.items())],
                             separators=(',',':')).encode()).hexdigest()
    if actual != EXPECTED:
        raise ValueError('partition digest mismatch')
    dev, held = [], []
    for i,r in enumerate(data):
        if r[2] in sigs:
            (held if source.held(semantic[i]) else dev).append((i,*r,sigs[r[2]]))
    byclass={}
    for r in held:
        byclass.setdefault(r[4],r)
    keys=sorted(byclass,key=lambda s:sha256(('X529:'+s).encode()).hexdigest())[192:264]
    chosen=[byclass[k] for k in keys]
    assert len(dev)==3985 and len(held)==855 and len(byclass)==394 and len(chosen)==72
    assert not {r[4] for r in dev}&{r[4] for r in held}
    return dev, chosen, actual


def balanced(family, probes, oracle):
    ids = tuple(range(len(family)))
    history = []
    while len(ids)>1 and len(history)<BUDGET:
        used = {w for w,_ in history}
        def minority(w):
            n = sum(accepts(family[i][1],w) for i in ids)
            return min(n,len(ids)-n)
        choices = [w for w in probes if w not in used and minority(w)]
        if not choices:
            break
        w=max(choices,key=minority)
        a=oracle(w)
        history.append((w,a))
        ids=tuple(i for i in ids if accepts(family[i][1],w)==a)
    return ids,history


def challenge_words(candidate, probes, mode):
    _,dfa,sig=candidate
    if mode=='uniform':
        rng=random.Random(int(sig,16))
        words={''.join(chr(rng.randrange(32,127)) for _ in range(n))
               for n in (0,1,2,4,8,16) for _ in range(32)}
        return sorted(words,key=lambda w:(len(w),sha256(w.encode()).hexdigest()))
    seeds=set(probes)
    seeds.update(w for w in (witness(dfa,desired=True),witness(dfa,desired=False)) if w is not None)
    words={''}
    for w in sorted(seeds):
        if len(w)>128:
            continue
        words.update((w,w[:-1],(w*2)[:128]))
        for i in range(len(w)+1):
            for c in ' aA09':
                words.add((w[:i]+c+w[i:])[:128])
                if i<len(w):
                    words.add(w[:i]+c+w[i+1:])
            if i<len(w):
                words.add(w[:i]+w[i+1:])
    return sorted(words,key=lambda w:(len(w),w))


def challenge(family, probes, initial, oracle, mode):
    ids,h=initial[0],list(initial[1])
    if mode=='pair' or len(ids)!=1 or len(h)>=BUDGET:
        return ids,h
    candidate=family[ids[0]]
    words=challenge_words(candidate,probes,mode)
    for j in range(BUDGET-len(h)):
        used={w for w,_ in h}
        remaining=[w for w in words if w not in used]
        if not remaining:
            break
        desired=j%2==0
        w=next((w for w in remaining if accepts(candidate[1],w)==desired),remaining[0])
        a=oracle(w); h.append((w,a))
        if accepts(candidate[1],w)!=a:
            ids=()
            break
    return ids,h


def replay(family, history):
    return tuple(i for i,(_,dfa,_) in enumerate(family)
                 if all(accepts(dfa,w)==a for w,a in history))


def controls():
    f,p,*_=prepare([(0,0,'a'),(1,0,'[a]')])
    initial=balanced(f,p,lambda w:w=='b')
    rejected=challenge(f,p,initial,lambda w:w=='b','boundary')
    kept=challenge(f,p,initial,lambda w:w=='a','boundary')
    mutant=list(kept[1]); mutant[0]=(mutant[0][0],not mutant[0][1])
    return [len(f)==1,not rejected[0] and rejected[1][0]==('a',False),
            kept[0]==(0,), replay(f,mutant)!=kept[0]]


def evaluate(rows,gold,reverse=False):
    metrics=defaultdict(Counter); audit=Counter(); receipts=[]; timings=Counter()
    for i,v,mode,items in reversed(rows) if reverse else rows:
        if mode!='typed':
            continue
        t=time.process_time()
        family,probes,invalid,checks,short,errors=prepare(items)
        audit.update({'invalid':invalid,'pair_products':checks,'short_pair_checks':short,'errors':errors})
        target,sig=gold[i]
        d=compile_regex(target)
        true=set()
        for j,(r,a,s) in enumerate(family):
            w=witness(a,d); audit['reference_products']+=1
            audit['errors']+=(w is None)!=(s==sig)
            if w is None:
                true.add(j)
            elif len(w)<=12:
                audit['short_reference_checks']+=1
                audit['errors']+=bool(re.fullmatch(r,w))!=accepts(a,w) or bool(re.fullmatch(target,w))!=accepts(d,w)
        timings['family_and_reference_cpu_s']+=time.process_time()-t
        def oracle(w):
            answer=accepts(d,w); audit['oracle_labels']+=1
            if len(w)<=12:
                audit['short_oracle_checks']+=1
                audit['errors']+=bool(re.fullmatch(target,w))!=answer
            return answer
        t=time.process_time()
        initial=balanced(family,probes,oracle)
        timings['shared_balanced_cpu_s']+=time.process_time()-t
        for m in ('pair','uniform','boundary'):
            t=time.process_time()
            ids,h=challenge(family,probes,initial,oracle,m)
            timings[m+'_additional_cpu_s']+=time.process_time()-t
            audit['replay_errors']+=replay(family,h)!=ids
            audit['budget_errors']+=len(h)>BUDGET or len(h)!=len({w for w,_ in h})
            audit['history_errors']+=h[:len(initial[1])]!=initial[1]
            c=metrics[f'{v}:{m}']
            c['queries']+=1; c['gold_present']+=bool(true); c['questions']+=len(h)
            c['challenge_questions']+=len(h)-len(initial[1])
            label='correct' if len(ids)==1 and ids[0] in true else 'wrong' if len(ids)==1 else 'empty' if not ids else 'multiple'
            c[label]+=1; c[('present_' if true else 'absent_')+label]+=1
            if label=='wrong':
                w=witness(family[ids[0]][1],d)
                audit['wrong_singleton_witnesses']+=w is not None
                audit['errors']+=w is None
            receipts.append((i,v,m,ids,h,label))
    return {k:dict(v) for k,v in sorted(metrics.items())},dict(audit),sorted(receipts),dict(timings)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('out',type=Path)
    args=p.parse_args()
    started=datetime.now(timezone.utc).isoformat(); wall=time.perf_counter();cpu=time.process_time()
    dev,selected,ds=partition(args.source);part=time.process_time()-cpu
    queries=[(i,v,x) for i,h,s,_,_ in selected for v,x in enumerate((h,s))]
    t=time.process_time()
    rows,_,pt=previous.propose([r[:4] for r in dev],queries)
    prop=time.process_time()-t
    gold={i:(t,s) for i,_,_,t,s in selected}
    t=time.process_time();a=evaluate(rows,gold);first=time.process_time()-t
    t=time.process_time();b=evaluate(rows,gold,True);reverse=time.process_time()-t
    metrics,audit,receipt,timings=a
    ctr=controls()
    adopt=[]
    for v in (0,1):
        pair,unif,bound=[metrics[f'{v}:{m}'] for m in ('pair','uniform','boundary')]
        adopt.append(bound.get('wrong',0)*4<=pair.get('wrong',0)*3 and
                     bound.get('correct',0)==pair.get('correct',0) and
                     bound.get('wrong',0)<=unif.get('wrong',0) and
                     bound['questions']<=unif['questions'])
    elapsed=time.perf_counter()-wall
    result=dict(started_at=started,completed_at=datetime.now(timezone.utc).isoformat(),
      partition_digest=ds,selected_classes=len(selected),selected_digest=previous.digest(sorted(r[4] for r in selected)),
      proposal_digest=previous.digest(rows),receipt_digest=previous.digest(receipt),
      reverse_digest=previous.digest(b[2]),metrics=metrics,audit=audit,controls=ctr,
      partition_cpu_s=part,proposal_cpu_s=prop,ranking_cpu_s=pt,first_eval_cpu_s=first,reverse_eval_cpu_s=reverse,
      first_policy_cpu=timings,reverse_policy_cpu=b[3],adoption_by_view=adopt,
      total_cpu_s=time.process_time()-cpu,total_wall_s=elapsed,
      gates=[ds==EXPECTED and len({r[4] for r in selected})==72,
             not audit['errors'],not audit['replay_errors'] and a[:3]==b[:3],
             not audit['budget_errors'] and not audit['history_errors'],all(ctr),elapsed<=360])
    args.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
