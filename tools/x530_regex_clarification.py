"""Reference-oracle clarification; no authorization."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from tools import x527_regex_split as source
from tools import x529_regex_proposals as previous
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
    keys=sorted(byclass,key=lambda s:sha256(('X529:'+s).encode()).hexdigest())[120:192]
    chosen=[byclass[k] for k in keys]
    assert len(dev)==3985 and len(held)==855 and len(byclass)==394 and len(chosen)==72
    assert not {r[4] for r in dev}&{r[4] for r in held}
    return dev, chosen, actual


def episode(family, probes, oracle, mode):
    survivors=tuple(range(len(family)))
    history=[]
    invalid=0
    for _ in range(0 if mode=='direct' else 4):
        if len(survivors)<=1:
            break
        unused=[w for w in probes if w not in {x[0] for x in history}]
        if not unused:
            break
        def minority(w):
            n=sum(accepts(family[i][1],w) for i in survivors)
            return min(n,len(survivors)-n)
        if mode=='passive':
            w=unused[0]
        else:
            split=[w for w in unused if minority(w)]
            if not split:
                break
            w=split[0] if mode=='first' else max(split,key=minority)
            invalid+=not minority(w)
        answer=oracle(w)
        history.append((w,answer))
        survivors=tuple(i for i in survivors if accepts(family[i][1],w)==answer)
    replay=tuple(i for i,(_,d,_) in enumerate(family)
                 if all(accepts(d,w)==a for w,a in history))
    if mode=='direct':
        survivors=survivors[:1]
        replay=replay[:1]
    return survivors,history,invalid,int(replay!=survivors)


def prepare(items):
    family=[]; seen=set(); invalid=0
    for _,_,t in items:
        c=previous.compiled(t)
        if c is None:
            invalid+=1; continue
        d,s=c
        if s not in seen:
            family.append((t,d,s)); seen.add(s)
    probes=set(); checks=errors=short=0
    for i,(ta,a,_) in enumerate(family):
        for tb,b,_ in family[i+1:]:
            w=witness(a,b); checks+=1
            if w is None or accepts(a,w)==accepts(b,w):
                errors+=1; continue
            probes.add(w)
            if len(w)<=12:
                short+=1
                errors+=bool(re.fullmatch(ta,w))!=accepts(a,w) or bool(re.fullmatch(tb,w))!=accepts(b,w)
    return family,sorted(probes,key=lambda w:(len(w),w)),invalid,checks,short,errors


def controls():
    f,p,_,_,_,e=prepare([(0,0,'a|b'),(1,0,'[ab]'),(2,0,'c')])
    a=episode(f,p,lambda w:False,'balanced')
    # A positive response to a word accepted by neither candidate exhausts the family.
    b=episode(f,['z'],lambda w:True,'passive')
    # The first distinguishing question leaves a false singleton for outside language 'd'.
    d=compile_regex('d')
    c=episode(f,p,lambda w:accepts(d,w),'balanced')
    return [len(f)==2,p==['a'] and not e,len(a[0])==1 and len(b[0])==0,
            len(c[0])==1 and witness(f[c[0][0]][1],d) is not None]


def evaluate(rows,gold,reverse=False):
    metrics=defaultdict(Counter); receipts=[]; audit=Counter()
    for i,v,mode,items in reversed(rows) if reverse else rows:
        if mode!='typed': continue
        family,probes,invalid,checks,short,errors=prepare(items)
        audit.update({'invalid':invalid,'pair_products':checks,'short_pair_checks':short,'errors':errors})
        target,sig=gold[i]
        d=compile_regex(target)
        true=set()
        for j,(t,a,s) in enumerate(family):
            w=witness(a,d); audit['reference_products']+=1
            audit['errors']+=(w is None)!=(s==sig)
            if w is None:
                true.add(j)
            elif len(w)<=12:
                audit['short_reference_checks']+=1
                audit['errors']+=bool(re.fullmatch(t,w))!=accepts(a,w) or bool(re.fullmatch(target,w))!=accepts(d,w)
        def oracle(w):
            answer=accepts(d,w)
            audit['oracle_labels']+=1
            if len(w)<=12:
                audit['short_oracle_checks']+=1
                audit['errors']+=bool(re.fullmatch(target,w))!=answer
            return answer
        for m in ('direct','passive','first','balanced'):
            ids,h,bad,replay=episode(family,probes,oracle,m)
            audit['invalid_splits']+=bad
            audit['replay_errors']+=replay
            c=metrics[f'{v}:{m}']
            c['queries']+=1
            c['gold_present']+=bool(true)
            c['questions']+=len(h)
            label='correct' if len(ids)==1 and ids[0] in true else 'wrong' if len(ids)==1 else 'empty' if not ids else 'multiple'
            c[label]+=1
            c[('present_' if true else 'absent_')+label]+=1
            if label=='wrong':
                w=witness(family[ids[0]][1],d)
                audit['wrong_singleton_witnesses']+=w is not None
                audit['errors']+=w is None
            receipts.append((i,v,m,ids,h,label))
    return {k:dict(v) for k,v in sorted(metrics.items())},dict(audit),sorted(receipts)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path); p.add_argument('out',type=Path)
    p.add_argument('--private-receipt',type=Path,required=True)
    args=p.parse_args()
    started=datetime.now(timezone.utc).isoformat(); wall=time.perf_counter(); cpu=time.process_time()
    dev,selected,ds=partition(args.source); part=time.process_time()-cpu
    queries=[(i,v,x) for i,h,s,_,_ in selected for v,x in enumerate((h,s))]
    before=time.process_time()
    rows,_,pt=previous.propose([r[:4] for r in dev],queries)
    proposal_cpu=time.process_time()-before
    args.private_receipt.write_text(json.dumps(rows,separators=(',',':')))
    gold={i:(t,s) for i,_,_,t,s in selected}
    before=time.process_time()
    metrics,audit,receipt=evaluate(rows,gold)
    elapsed_first=time.process_time()-before
    before=time.process_time()
    m2,a2,r2=evaluate(rows,gold,True)
    elapsed_reverse=time.process_time()-before
    ctr=controls()
    actual=time.perf_counter()-wall
    direct=metrics['0:direct']; balance=metrics['0:balanced']
    result={'started_at':started,'completed_at':datetime.now(timezone.utc).isoformat(),
            'partition_digest':ds,'selected_classes':len(selected),
            'selected_digest':previous.digest(sorted(r[4] for r in selected)),
            'proposal_digest':previous.digest(rows),'receipt_digest':previous.digest(receipt),
            'metrics':metrics,'audit':audit,'controls':ctr,
            'partition_cpu_s':part,'proposal_cpu_s':proposal_cpu,'ranking_cpu_s':pt,
            'first_eval_cpu_s':elapsed_first,'reverse_eval_cpu_s':elapsed_reverse,
            'total_cpu_s':time.process_time()-cpu,'total_wall_s':actual,
            'gates':[ds==EXPECTED and len(selected)==72 and len(set(r[4] for r in selected))==72,
                     not audit['errors'],not audit['invalid_splits'] and not audit['replay_errors'] and (metrics,audit,receipt)==(m2,a2,r2),
                     balance.get('correct',0)>=direct.get('correct',0) and balance.get('wrong',0)<=direct.get('wrong',0),all(ctr),actual<=360]}
    args.out.write_text(json.dumps(result,indent=2)+'\n'); print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
