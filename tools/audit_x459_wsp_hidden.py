"""Independent stdlib evaluator of observed outcomes and membership receipts."""
import copy,gzip,hashlib,itertools,json,random,struct,sys
from collections import defaultdict, deque
from pathlib import Path

POLICIES=('none','passive','active','full')
DTYPES={'float64':'d','float32':'f','float16':'e'}

def word_trace(m,w):
    table,labels=m
    state=0; ss=[0]
    for x in w:
        state=table[state][x];ss.append(state)
    return ss,[labels[s] for s in ss]

def equivalent(a,b):
    pending=[(0,0)]; visited=set()
    while pending:
        i,j=pending.pop()
        if (i,j) in visited:continue
        visited.add((i,j))
        if a[1][i]!=b[1][j]:return False
        pending.extend((a[0][i][x],b[0][j][x]) for x in range(2))
    return True

def reference_bank():
    words=[tuple(int(c) for c in f'{i:0{k}b}') if k else () for k in range(6) for i in range(2**k)]
    signatures={}
    for table in itertools.product(itertools.product(range(3),repeat=2),repeat=3):
        for labels in itertools.product(range(2),repeat=3):
            m=(table,labels)
            sig=tuple(word_trace(m,w)[1][-1] for w in words)
            if sig in signatures:
                if not equivalent(m,signatures[sig]):raise AssertionError('signature collision')
            else:signatures[sig]=m
    return words,list(signatures),list(signatures.values())

def decode(x):return tuple(tuple(r) for r in x['table']),tuple(x['outputs'])

def audit_probes(words,sigs,teacher,mode,order,probes,budget):
    candidates=list(range(len(sigs)));used=set()
    for step,p in enumerate(probes):
        assert step<budget and len(candidates)>1
        q,y,count=p; assert q not in used and 0<=q<len(words)
        if mode=='passive':
            assert q==order[step]
        else:
            def balance(k):
                if k in used:return -1
                ones=sum(sigs[i][k] for i in candidates)
                return min(ones,len(candidates)-ones)
            expected=max(range(len(words)),key=balance)
            assert q==expected and balance(q)>0
        assert y==word_trace(teacher,words[q])[1][-1]
        candidates=[i for i in candidates if sigs[i][q]==y]
        assert len(candidates)==count
        used.add(q)
    assert len(probes)==budget or len(candidates)<=1
    return candidates

def expected_digest(m,word,d):
    states,bits=word_trace(m,word)
    out=bytearray()
    for t in range(len(word)+4):
        pos=min(t,len(word))
        row=[0.]*(3+33+1)
        row[states[pos]]=row[3+pos]=1.
        row[-1]=float(t>len(word))
        out.extend(struct.pack('<'+DTYPES[d]*len(row),*row))
    return hashlib.sha256(out).hexdigest(),bits

def audit_group(rec,fx,words,sigs,reps):
    mode=rec['policy']; assert mode in POLICIES and rec['index']==fx['index']
    teacher=decode(fx['teacher']); assert teacher==reps[fx['teacher_id']]
    budget={'none':0,'passive':8,'active':8,'full':63}[mode]
    candidates=audit_probes(words,sigs,teacher,mode,fx['passive_order'],rec['probes'],budget)
    assert candidates==rec['candidates'] and fx['teacher_id'] in candidates
    assert len(rec['tests'])==len(fx['tests'])==12
    stats=defaultdict(int);stats['identified']=int(len(candidates)==1)
    stats['queries']=len(rec['probes']);stats['symbols']=sum(len(words[q]) for q,_,_ in rec['probes'])
    for ix,(w,row) in enumerate(zip(fx['tests'],rec['tests'])):
        assert row['ix']==ix
        _,truth=word_trace(teacher,w)
        traces=[word_trace(reps[i],w)[1] for i in candidates]
        prefix=[]
        for column in zip(*traces):
            if len(set(column))>1:break
            prefix.append(column[0])
        verdict='hold' if len(prefix)<len(truth) else 'correct' if prefix==truth else 'wrong'
        assert row['verdict']==verdict and row['consensus']==prefix and row['guess']==traces[0]
        stats[verdict]+=1;stats['prefix']+=len(prefix)
        stats['guess_correct' if traces[0]==truth else 'guess_wrong']+=1
        assert set(row['numerical'])==(set(DTYPES) if len(candidates)==1 else set())
        for d,numeric in row['numerical'].items():
            digest,bits=expected_digest(reps[candidates[0]],w,d)
            assert numeric['digest']==digest and numeric['bits']==bits==truth
            assert 0.9<numeric['min_margin']<=1.001
            stats['traces']+=1
    return stats

def audit(path):
    words,sigs,reps=reference_bank()
    fx=json.loads((path/'fixtures.json').read_text())
    receipt_path=path/'receipts.jsonl'
    raw=receipt_path.read_bytes() if receipt_path.exists() else gzip.decompress((path/'receipts.jsonl.gz').read_bytes())
    receipts=[json.loads(r) for r in raw.splitlines()]
    assert fx['labeled']==5832 and fx['bank_size']==len(reps)
    rng=random.Random(4592026); chosen=rng.sample(range(len(reps)),24)
    assert len(fx['fixtures'])==24 and len(receipts)==96
    stats={p:defaultdict(int) for p in POLICIES}
    for ix,f in enumerate(fx['fixtures']):
        assert f['index']==ix and f['teacher_id']==chosen[ix]
        expected=[[rng.randrange(2) for _ in range(n)] for n in (6,12,24,32) for _ in range(3)]
        order=list(range(len(words)));rng.shuffle(order)
        assert f['tests']==expected and f['passive_order']==order
        for j,mode in enumerate(POLICIES):
            r=receipts[ix*4+j];assert r['policy']==mode
            for k,v in audit_group(r,f,words,sigs,reps).items():stats[mode][k]+=v
    controls=fx['controls']; m=decode(controls['ood'])
    assert m==(((0,1),(1,2),(2,3),(3,3)),(0,0,0,1))
    remaining=audit_probes(words,sigs,m,'full',[],controls['ood_adaptive_probes'],63)
    assert remaining==controls['ood_adaptive_candidates']
    exhaustive=[i for i,sg in enumerate(sigs) if sg==tuple(word_trace(m,w)[1][-1] for w in words)]
    assert exhaustive==controls['ood_exhaustive_candidates']==[]
    ood_false_certified=len(remaining)==1 and not equivalent(m,reps[remaining[0]])
    assert controls['wrong_teacher']==chosen[0] and controls['false_teacher']==chosen[1]
    true=reps[chosen[0]];fake=reps[chosen[1]]
    assert audit_probes(words,sigs,fake,'full',[],controls['wrong_probes'],63)==controls['wrong_candidates']==[chosen[1]]
    w=controls['wrong_witness'];assert word_trace(true,w)[1][-1]!=word_trace(fake,w)[1][-1]
    # Two corruption controls; neither may pass the independent gate.
    f=fx['fixtures'][0]; sample=receipts[3]
    for name in ('trace','oracle'):
        r=copy.deepcopy(sample)
        if name=='trace':r['tests'][0]['numerical']['float64']['digest']='0'*64
        else:r['probes'][0][1]=1-r['probes'][0][1]
        try: audit_group(r,f,words,sigs,reps)
        except AssertionError:pass
        else:raise AssertionError('corrupt '+name+' passed')
    score=json.loads((path/'score.json').read_text())
    for p,stat in stats.items():
        for k,v in stat.items():assert score['policies'][p][k]==v
        for k in ('correct','wrong','hold','traces'):assert score['policies'][p][k]==stat[k]
    return dict(classes=len(reps),labeled=5832,groups=96,trace_hashes=sum(v['traces'] for v in stats.values()),stats=stats,ood_exhaustive_empty=True,ood_false_certified=ood_false_certified,wrong_oracle_distinguished=True,corruptions_rejected=2,receipt_sha256=hashlib.sha256(raw).hexdigest())

if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),sort_keys=True,indent=2))
