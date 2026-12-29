"""Independent full labeled enumeration and query transcript verification."""
import gzip,hashlib,itertools,json,random,sys,time,resource
from collections import deque
from pathlib import Path
import numpy as np

WORDS=[w for n in range(7) for w in itertools.product(range(2),repeat=n)]
MODES=('unchecked','random4','challenge4','random8','challenge8','exhaustive','challengefull')
def sig(m, words=WORDS):
    out=[]
    for w in words:
        node=0
        for symbol in w:node=m['table'][node][symbol]
        out.append(m['outputs'][node])
    return tuple(out)
def labeled_bank():
    # No canonical numbering or reachability filter. Independent direct word
    # evaluation over all labeled tables and 16 output masks.
    numbers=np.arange(4**8,dtype=np.uint32)
    table=np.stack([(numbers//4**k)%4 for k in range(8)],axis=1).astype(np.uint8)
    states=[]
    for word in WORDS:
        state=np.zeros(len(numbers),dtype=np.uint8)
        for symbol in word:
            state=table[numbers,2*state+symbol]
        states.append(state)
    states=np.stack(states,axis=1)
    encoded=[]
    for mask in range(16):
        bits=((mask>>states)&1).astype(np.uint8)
        encoded.append(np.packbits(bits,axis=1))
    return np.unique(np.concatenate(encoded),axis=0)
def small_bank():
    seen={}
    for row in itertools.product(range(3),repeat=6):
        for bits in itertools.product(range(2),repeat=3):
            m={'table':[row[:2],row[2:4],row[4:]],'outputs':bits}
            s=sig(m,WORDS[:63])
            if s not in seen:seen[s]=m
    return np.array(list(seen),dtype=np.uint8),list(seen.values())
def counter(a,b):
    # Distinction search through all shortlex words by partition bound.
    if not a:return None
    for n in range(len(a['outputs'])+len(b['outputs'])-1):
        for w in itertools.product(range(2),repeat=n):
            if sig(a,[w])!=sig(b,[w]):return list(w)
    return None
def audit(records,score,packed,pred,small,small_machines):
    assert len(records)==80 and score['classes']==len(packed)
    assert score['bank_sha256']==hashlib.sha256(packed.tobytes()).hexdigest()
    lower={tuple(row) for row in small.tolist()}
    higher=[i for i,p in enumerate(pred) if tuple(p[:63]) not in lower]
    assert len(higher)==score['strict_four']
    rng=random.Random(4602026)
    excluded=set(random.Random(4592026).sample(range(len(small)),24))
    chosen=rng.sample([i for i in range(len(small)) if i not in excluded],24)
    chosen4=rng.sample(higher,48)
    totals={}
    for i,r in enumerate(records):
        assert r['index']==i
        teacher=r['teacher'];truth=np.array(sig(teacher))
        if i<24:
            assert r['group']=='three' and sig(teacher,WORDS[:63])==tuple(small[chosen[i]])
        elif i<72:
            assert r['group']=='four' and np.array_equal(truth,pred[chosen4[i-24]])
        else:
            n=4+(i-72)//4;symbol=((i-72)%4)//2;flip=(i-72)%2
            expect={'table':[[min(n-1,j+int(a==symbol)) for a in (0,1)] for j in range(n)],'outputs':[int(j==n-1)^flip for j in range(n)]}
            assert teacher==expect and r['group']==f'delayed{n}'
        ids=np.arange(len(small));used=set();probe=[]
        while len(ids)>1:
            sums=small[ids].sum(axis=0).astype(int)
            scores=np.minimum(sums,len(ids)-sums)
            for q in used:scores[q]=0
            q=int(np.argmax(scores))
            if scores[q]==0:break
            y=int(truth[q]);ids=ids[small[ids,q]==y]
            probe.append([q,y,len(ids)]);used.add(q)
        assert probe==r['init']
        initial='reject' if not len(ids) else 'singleton' if len(ids)==1 else 'hold'
        assert initial==r['initial']
        order=list(range(127));rng.shuffle(order);assert order==r['random_order']
        candidate=r['candidate'];witness=counter(candidate,teacher)
        assert witness==r['witness']
        if initial=='singleton':assert sig(candidate,WORDS[:63])==tuple(small[ids[0]])
        else:assert candidate is None
        active=pred
        for q,y,_ in probe:active=active[active[:,q]==y]
        for mode in MODES:
            trail=[];rem=len(active);seen=set(used)
            if candidate is None:status=initial
            elif mode=='unchecked':status='certify';rem=None
            else:
                wanted=np.array(sig(candidate))
                rivals=active[np.any(active!=wanted,axis=1)]
                budget=127 if mode in ('challengefull','exhaustive') else int(mode[-1])
                status='hold'
                for _ in range(budget):
                    if not len(rivals):break
                    if mode.startswith('challenge'):
                        counts=np.count_nonzero(rivals!=wanted,axis=0)
                        best=max((q for q in range(127) if q not in seen),key=lambda q:(counts[q],-q))
                    else:best=next(q for q in (range(127) if mode=='exhaustive' else order) if q not in seen)
                    seen.add(best);y=int(truth[best]);rivals=rivals[rivals[:,best]==y]
                    trail.append([best,y,len(rivals)])
                    if y!=wanted[best]:status='reject';break
                rem=len(rivals)
                if status!='reject' and not rem:status='certify'
            assert r['results'][mode]==dict(result=status,probes=trail,remaining=rem)
            s=totals.setdefault(r['group'],{}).setdefault(mode,dict(correct_cert=0,false_cert=0,reject=0,false_reject=0,hold=0,queries=0,symbols=0,init_queries=0,init_symbols=0,initial_singleton=0))
            s['init_queries']+=len(probe);s['init_symbols']+=sum(len(WORDS[q]) for q,_,_ in probe)
            s['initial_singleton']+=candidate is not None;s['queries']+=len(trail);s['symbols']+=sum(len(WORDS[q]) for q,_,_ in trail)
            key=('false_cert' if witness is not None else 'correct_cert') if status=='certify' else ('false_reject' if r['group']=='three' else 'reject') if status=='reject' else 'hold'
            s[key]+=1
    for g,arms in totals.items():
        for mode,s in arms.items():
            assert s=={k:v for k,v in score['groups'][g][mode].items() if k!='cpu_s'}
    return totals

def main(path):
    start=time.perf_counter();cpu=time.process_time()
    packed=labeled_bank();pred=np.unpackbits(packed,axis=1)[:,:127]
    small,machines=small_bank()
    score=json.loads((path/'score.json').read_text());raw=gzip.decompress((path/'receipts.json.gz').read_bytes());assert hashlib.sha256(raw).hexdigest()==score['receipt_sha256']
    records=json.loads(raw)
    totals=audit(records,score,packed,pred,small,machines)
    controls=0
    for choice in ('query','outcome'):
        altered=json.loads(raw)
        if choice=='query':altered[0]['init'][0][1]^=1
        else:altered[0]['results']['unchecked']['result']='hold'
        try:audit(altered,score,packed,pred,small,machines)
        except AssertionError:controls+=1
        else:raise AssertionError('corruption accepted')
    assert controls==2
    result=dict(classes=len(packed),all_labeled=4**8*16,strict_four=score['strict_four'],small_classes=len(small),cases=len(records),policies=7,corruptions_rejected=controls,bank_sha256=score['bank_sha256'],receipt_sha256=score['receipt_sha256'],totals=totals,cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (path/'audit.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print('Independent audit:',len(packed),'classes;',len(records)*7,'policy outcomes;',controls,'mutations rejected')
if __name__=='__main__':main(Path(sys.argv[1]))
