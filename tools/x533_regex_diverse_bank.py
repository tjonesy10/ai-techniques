"""Candidate-only diverse semantic banks, offline reference-oracle evaluation."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
import re
import time
from tools import x527_regex_split as source
from tools import x529_regex_proposals as previous
from tools import x532_regex_falsification as challenge
from tools.x530_regex_clarification import prepare
from tools.x528_regex_semantic import compile_regex, signature, witness, accepts, Unsupported
EXPECTED = previous.EXPECTED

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
    keys=sorted(byclass,key=lambda s:sha256(('X529:'+s).encode()).hexdigest())[264:336]
    chosen=[byclass[k] for k in keys]
    assert len(dev)==3985 and len(held)==855 and len(byclass)==394 and len(chosen)==72
    assert not {r[4] for r in dev}&{r[4] for r in held}
    return dev, chosen, actual

def candidates(dev, queries, reverse=False):
    indexed=defaultdict(list)
    for i,h,s,target in reversed(dev) if reverse else dev:
        for v,text in enumerate((h,s)):
            tokens,shape,slots=previous.analyze(text,'typed')
            parts=previous.template(target,slots)
            if parts is not None:
                indexed[shape].append((i,v,previous.features(tokens),parts))
    result=[]
    counts=Counter()
    for i,v,text in reversed(queries) if reverse else queries:
        tokens,shape,slots=previous.analyze(text,'typed')
        f=previous.features(tokens)
        ranked=[]
        for j,w,g,parts in indexed[shape]:
            n=len(f&g)
            if n:
                ranked.append((-n/len(f|g),j,w,parts))
        seen=set(); sigs=set(); pool=[]
        for _,j,w,parts in sorted(ranked,key=lambda x:x[:3]):
            target=previous.render(parts,slots)
            if target in seen:
                continue
            seen.add(target); counts['rendered']+=1
            c=previous.compiled(target)
            if c is None:
                counts['invalid']+=1; continue
            d,sig=c
            if sig in sigs:
                counts['aliases']+=1;continue
            sigs.add(sig);pool.append((j,w,target))
            if len(pool)==20:
                break
        result.append((i,v,pool))
    return sorted(result),dict(counts)


def diverse(family, cap=10):
    if not family:
        return ()
    words={''}
    for _,d,_ in family:
        for desired in (True,False):
            w=witness(d,desired=desired)
            if w is not None:
                words.update((w,w[:-1],(w*2)[:128]))
    words=sorted(words)
    vectors=[tuple(accepts(d,w) for w in words) for _,d,_ in family]
    selected=[0]
    def d(i,j):
        return sum(a!=b for a,b in zip(vectors[i],vectors[j]))
    while len(selected)<min(cap,len(family)):
        choices=[i for i in range(len(family)) if i not in selected]
        selected.append(max(choices,key=lambda i:(min(d(i,j) for j in selected),-i)))
    return tuple(selected)


def allocate(items):
    pool=[(t,*previous.compiled(t)) for _,_,t in items]
    return pool,{'rank5':tuple(range(min(5,len(pool)))),
                 'rank10':tuple(range(min(10,len(pool)))),
                 'diverse10':diverse(pool)}


def evaluate(rows, gold, reverse=False):
    metrics=defaultdict(Counter);audit=Counter();receipts=[];times=Counter()
    for i,v,items in reversed(rows) if reverse else rows:
        t=time.process_time()
        pool,banks=allocate(items)
        times['allocation']+=time.process_time()-t
        audit['bank_errors']+=len(banks['rank10'])!=len(banks['diverse10']) or any(
              len(ids)!=len(set(ids)) or any(j<0 or j>=len(pool) for j in ids) for ids in banks.values())
        target,sig=gold[i]; ref=compile_regex(target); true=set()
        for j,(r,d,s) in enumerate(pool):
            w=witness(d,ref);audit['pool_products']+=1
            audit['errors']+=(w is None)!=(s==sig)
            if w is None:
                true.add(j)
            elif len(w)<=12:
                audit['short_pool_checks']+=1
                audit['errors']+=bool(re.fullmatch(r,w))!=accepts(d,w) or bool(re.fullmatch(target,w))!=accepts(ref,w)
        def oracle(w):
            a=accepts(ref,w);audit['oracle_labels']+=1
            if len(w)<=12:
                audit['short_oracle_checks']+=1
                audit['errors']+=a!=bool(re.fullmatch(target,w))
            return a
        for name,ids in banks.items():
            t=time.process_time()
            bank,probes,invalid,products,short,errors=prepare([items[j] for j in ids])
            audit.update({'pair_products':products,'short_pair_checks':short,'errors':errors+invalid})
            initial=challenge.balanced(bank,probes,oracle)
            survivors,history=challenge.challenge(bank,probes,initial,oracle,'boundary')
            audit['replay_errors']+=challenge.replay(bank,history)!=survivors
            audit['budget_errors']+=len(history)>6 or len(history)!=len(set(w for w,_ in history))
            label='empty' if not survivors else 'multiple' if len(survivors)>1 else 'correct' if ids[survivors[0]] in true else 'wrong'
            if label=='wrong':
                w=witness(bank[survivors[0]][1],ref)
                audit['wrong_witnesses']+=w is not None
                audit['errors']+=w is None
            m=metrics[f'{v}:{name}']
            m.update({'queries':1,'pool_present':bool(true),'bank_present':bool(set(ids)&true),'questions':len(history),'members':len(ids),label:1})
            receipts.append((i,v,name,ids,survivors,history,label))
            times[name]+=time.process_time()-t
    return {k:dict(v) for k,v in sorted(metrics.items())},dict(audit),sorted(receipts),dict(times)


def controls():
    fam,_,*_=prepare([(0,0,'a'),(1,0,'[a]'),(2,0,'a?'),(3,0,'b')])
    # The longest Hamming distance from 'a' is 'b' on {'','a','b','aa','bb'}.
    ids=diverse(fam,2)
    h=[('a',True),('',False)]
    return [len(fam)==3,ids[0]==0,len(ids)==2,ids[1]==2,
            challenge.replay(fam,h)==(0,) and challenge.replay(fam,[('a',False),('',False)])!=(0,)]


def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);args=p.parse_args()
    started=datetime.now(timezone.utc).isoformat();wall=time.perf_counter();cpu=time.process_time()
    dev,selected,ds=partition(args.source);partition_cpu=time.process_time()-cpu
    queries=[(i,v,t) for i,h,s,_,_ in selected for v,t in enumerate((h,s))]
    training=[x[:4] for x in dev]
    t=time.process_time();rows,counts=candidates(training,queries);proposal_cpu=time.process_time()-t
    t=time.process_time();rev_rows,rev_counts=candidates(training,queries,True);reverse_proposal_cpu=time.process_time()-t
    gold={i:(t,sig) for i,_,_,t,sig in selected}
    t=time.process_time();a=evaluate(rows,gold);eval_cpu=time.process_time()-t
    t=time.process_time();b=evaluate(rev_rows,gold,True);reverse_eval_cpu=time.process_time()-t
    metrics,audit,receipt,times=a;ctr=controls()
    adopt=[]
    for v in (0,1):
        r,d=[metrics[f'{v}:{m}'] for m in ('rank10','diverse10')]
        adopt.append(d.get('correct',0)>=r.get('correct',0)+3 and d.get('wrong',0)<=r.get('wrong',0)
                     and 10*d['questions']<=11*r['questions'])
    elapsed=time.perf_counter()-wall
    result=dict(started_at=started,completed_at=datetime.now(timezone.utc).isoformat(),
      partition_digest=ds,selected_classes=len(selected),selected_digest=previous.digest(sorted(r[4] for r in selected)),
      pool_digest=previous.digest(rows),receipt_digest=previous.digest(receipt),reverse_digest=previous.digest(b[2]),
      counts=counts,metrics=metrics,audit=audit,controls=ctr,adoption_by_view=adopt,
      partition_cpu_s=partition_cpu,proposal_cpu_s=proposal_cpu,reverse_proposal_cpu_s=reverse_proposal_cpu,
      eval_cpu_s=eval_cpu,reverse_eval_cpu_s=reverse_eval_cpu,first_policy_cpu=times,reverse_policy_cpu=b[3],
      total_cpu_s=time.process_time()-cpu,total_wall_s=elapsed,
      gates=[ds==EXPECTED and len({r[4] for r in selected})==72,
             not audit['errors'],not audit['replay_errors'] and not audit['budget_errors'],
             not audit['bank_errors'],all(ctr) and rows==rev_rows and counts==rev_counts and a[:3]==b[:3],
             elapsed<=600])
    args.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
