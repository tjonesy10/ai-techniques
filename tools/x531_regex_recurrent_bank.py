"""Compile bounded candidate DFAs to shared recurrent one-hot weight banks."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import resource
import time

import numpy as np
from tools import x529_regex_proposals as proposals
from tools import x530_regex_clarification as prior
from tools.x528_regex_semantic import canonical, witness

EXPECTED = 'cc57803e7a1bc08661f57ea1ddf7941825bbe5db7683149690eea8f971622945'

def minimize(d):
    rows = canonical(d)
    return tuple(x[0] for x in rows), tuple(x[1] for x in rows)

def make_words(family, bank_id):
    probes = set()
    for j, (_, _, a) in enumerate(family):
        for _, _, b in family[j+1:]:
            w = witness(a,b)
            if w is not None:
                probes.add(w)
    ordered = sorted(probes,key=lambda w:(len(w),w))[:16]
    words = {'', *ordered}
    for n in (1,8,32,128):
        raw = sha256(repr((bank_id,n)).encode()).digest()
        words.add(''.join(chr(32+raw[i%len(raw)]%95) for i in range(n)))
    nonempty = next((w for w in ordered if w),'')
    if nonempty:
        words.add((nonempty*(128//len(nonempty)+1))[:128])
    return sorted(words,key=lambda w:(len(w),w))

def encode(words):
    a = np.full((max(map(len,words),default=0),len(words)),95,dtype=np.int16)
    for j,w in enumerate(words):
        a[:len(w),j] = [ord(c)-32 for c in w]
    return a

def scalar(family,words):
    traces = np.zeros((max(map(len,words),default=0)+1,len(family),len(words)),dtype=np.int16)
    verdicts = np.zeros(traces.shape,dtype=bool)
    errors = short = 0
    for i,(pattern,raw,(fin,t)) in enumerate(family):
        for j,w in enumerate(words):
            s = r = 0
            verdicts[0,i,j] = fin[0]
            errors += int(fin[0]!=raw[0][0])
            for k in range(traces.shape[0]-1):
                if k<len(w):
                    a=ord(w[k])-32
                    s=t[s][a]; r=raw[1][r][a]
                traces[k+1,i,j]=s
                verdicts[k+1,i,j]=fin[s]
                errors += int(fin[s]!=raw[0][r])
            if len(w)<=12:
                short+=1
                errors+=int(bool(re.fullmatch(pattern,w))!=verdicts[-1,i,j])
    return traces,verdicts,errors,short

def table(family):
    size=max(len(x[2][0]) for x in family)
    c=len(family)
    t=np.broadcast_to(np.arange(size,dtype=np.int16),(c,96,size)).copy()
    f=np.zeros((c,size),dtype=bool)
    for i,(_,_,(fin,tr)) in enumerate(family):
        t[i,:95,:len(fin)]=np.array(tr,dtype=np.int16).T
        f[i,:len(fin)]=fin
    return t,f

def quotient(t):
    """All real state transition columns (padding always identity)."""
    groups={}; reps=[]; mapping=[]
    for a in range(95):
        key=t[:,a,:].tobytes()
        if key not in groups:
            groups[key]=len(reps);reps.append(a)
        mapping.append(groups[key])
    mapping.append(len(reps));reps.append(95)
    m=np.array(mapping,dtype=np.int16)
    reduced=t[:,reps,:].copy()
    return reduced,m,int(not np.array_equal(reduced[:,m,:],t))

def weights(t,dtype):
    c,a,s=t.shape
    w=np.zeros((c,a,s,s),dtype=dtype)
    w[np.arange(c)[:,None,None],np.arange(a)[None,:,None],t,np.arange(s)[None,None,:]]=1
    return w

def audit_weights(w,t):
    return int(np.any((w!=0)&(w!=1)))+int(not np.all(w.sum(axis=-2)==1))+int(not np.array_equal(w.argmax(axis=-2),t))

def indexed(t,f,encoded):
    state=np.zeros((t.shape[0],encoded.shape[1]),dtype=np.int16)
    trace=[state.copy()]
    c=np.arange(t.shape[0])[:,None]
    for syms in encoded:
        state=t[c,syms[None,:],state]
        trace.append(state.copy())
    trace=np.stack(trace)
    return trace,f[c,trace]

def recurrent(w,f,encoded):
    c,_,s,_=w.shape
    state=np.zeros((c,encoded.shape[1],s),dtype=w.dtype)
    state[:,:,0]=1
    trace=[state.argmax(axis=-1).astype(np.int16)]
    errors=0
    for syms in encoded:
        selected=w[:,syms,:,:]
        state=np.einsum('cwoi,cwi->cwo',selected,state,optimize=False)
        errors+=int(np.any((state!=0)&(state!=1)) or np.any(state.sum(axis=-1)!=1))
        trace.append(state.argmax(axis=-1).astype(np.int16))
    trace=np.stack(trace)
    return trace,f[np.arange(c)[:,None],trace],errors

def equal(a,b):
    return np.array_equal(a[0],b[0]) and np.array_equal(a[1],b[1])

def timed(fn):
    c=time.process_time(); w=time.perf_counter()
    out=fn()
    return out,time.process_time()-c,time.perf_counter()-w

def evaluate(banks, reverse=False):
    metrics={k:Counter() for k in ('scalar','table','full32','full16','quotient32','quotient16')}
    audit=Counter(); receipts=[]
    for key,family in reversed(banks) if reverse else banks:
        if not family:
            audit['empty_banks']+=1;continue
        words=make_words(family,key); encoded=encode(words)
        ref,c,w=timed(lambda:scalar(family,words))
        metrics['scalar'].update(cpu_s=c,wall_s=w)
        audit.update(raw_prefix_errors=ref[2],short_python_checks=ref[3])
        audit['prefix_checks']+=ref[0].size
        audit['word_candidate_pairs']+=len(words)*len(family)
        audit['unpadded_transitions']+=sum(map(len,words))*len(family)
        audit['max_word_length']=max(audit['max_word_length'],max(map(len,words)))
        for _,raw,d in family:
            audit['canonical_products']+=1
            audit['canonical_errors']+=witness(raw,d) is not None
        (t,f),c,w=timed(lambda:table(family))
        metrics['table'].update(compile_cpu_s=c,compile_wall_s=w,bytes=t.nbytes+f.nbytes)
        base,c,w=timed(lambda:indexed(t,f,encoded))
        metrics['table'].update(cpu_s=c,wall_s=w)
        audit['table_errors']+=not equal(base,ref)
        (qt,m,err),qc,qw=timed(lambda:quotient(t))
        audit['alphabet_checks']+=t.size
        audit['alphabet_errors']+=err
        audit['symbols_full']+=96
        audit['symbols_quotient']+=qt.shape[1]
        for name,dtype in (('full32',np.float32),('full16',np.float16),
                           ('quotient32',np.float32),('quotient16',np.float16)):
            reduced=name.startswith('quotient'); tr=qt if reduced else t
            weight,cc,ww=timed(lambda:weights(tr,dtype))
            metrics[name].update(compile_cpu_s=cc+(qc if reduced else 0),
                                 compile_wall_s=ww+(qw if reduced else 0),
                                 bytes=weight.nbytes+f.nbytes+(m.nbytes if reduced else 0))
            audit['matrix_checks']+=tr.size
            audit['matrix_errors']+=audit_weights(weight,tr)
            answer,c,w=timed(lambda:recurrent(weight,f,m[encoded] if reduced else encoded))
            metrics[name].update(cpu_s=c,wall_s=w)
            audit[name+'_errors']+=not equal(answer,ref) or answer[2]!=0
            # First nonempty word, transition at the actual start state. Mutate
            # the entire column while keeping a valid one-hot successor.
            if name=='quotient32' and weight.shape[-1]>1:
                j=next((j for j,x in enumerate(words) if x),None)
                if j is not None:
                    a=int(m[encoded[0,j]]); s=int(qt[0,a,0]); other=(s+1)%len(family[0][2][0])
                    if other!=s:
                        weight[0,a,s,0]=0;weight[0,a,other,0]=1
                        # The first changed prefix must be visible even if final
                        # acceptance happens to agree. Full matrix check also holds.
                        bad=recurrent(weight,f,m[encoded[:,j:j+1]])
                        audit['weight_mutants']+=1
                        audit['weight_detected']+=int(bad[0][1,0,0]!=ref[0][1,0,j] and audit_weights(weight,qt)>0)
            del weight
        bad=(ref[0].copy(),ref[1].copy())
        bad[1][-1,0,0]=not bad[1][-1,0,0]
        audit['verdict_mutants']+=1; audit['verdict_detected']+=not equal(bad,ref)
        bad=(ref[0].copy(),ref[1].copy())
        bad[0][0,0,0]+=1
        audit['trace_mutants']+=1; audit['trace_detected']+=not equal(bad,ref)
        receipts.append((key,proposals.digest([words,[x[0] for x in family],ref[0].tolist(),ref[1].tolist()])))
    return {k:dict(v) for k,v in metrics.items()},dict(audit),proposals.digest(sorted(receipts))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('out',type=Path)
    args=p.parse_args()
    started=datetime.now(timezone.utc).isoformat();cpu=time.process_time();wall=time.perf_counter()
    (dev,selected,ds),part,_=timed(lambda:prior.partition(args.source))
    queries=[(i,v,x) for i,h,s,_,_ in selected for v,x in enumerate((h,s))]
    (rows,_,_),prep,_=timed(lambda:proposals.propose([r[:4] for r in dev],queries))
    pd=proposals.digest(rows)
    if pd!=EXPECTED: raise ValueError('proposal digest mismatch')
    c=time.process_time(); banks=[]; excluded=Counter()
    for i,v,mode,items in [r for r in rows if r[2]=='typed'][:24]:
        unique=set();family=[]
        for _,_,t in items:
            comp=proposals.compiled(t)
            if comp is None: excluded['invalid']+=1;continue
            raw,sig=comp
            if sig in unique: excluded['alias']+=1;continue
            unique.add(sig);d=minimize(raw)
            if len(d[0])>32: excluded['over_cap']+=1;continue
            family.append((t,raw,d))
        banks.append(((i,v),family))
    build=time.process_time()-c
    first,a,d=evaluate(banks)
    second,b,d2=evaluate(banks,True)
    def cost(m,name):
        x=m[name];return x.get('compile_cpu_s',0)+x['cpu_s']
    def economic(m):
        # Identical table construction charged to the recurrent arms too.
        return min(cost(m,'quotient32'),cost(m,'quotient16'))+m['table']['compile_cpu_s'] <= cost(m,'table')
    n=sum(len(f) for _,f in banks)
    errkeys=['raw_prefix_errors','canonical_errors','table_errors','alphabet_errors','matrix_errors']
    gates=[ds==prior.EXPECTED and pd==EXPECTED and len(banks)==24 and n>=24,
           all(a.get(k,0)==0 for k in errkeys[:3]),
           all(a.get(k+'_errors',0)==0 for k in ('full32','full16','quotient32','quotient16')),
           all(a.get(k,0)==0 for k in errkeys[3:]) and all(a[k+'_mutants']==a[k+'_detected'] and a[k+'_mutants']>0 for k in ('weight','verdict','trace')),
           a==b and d==d2 and first['quotient32']['bytes']<first['full32']['bytes'] and first['quotient16']['bytes']<first['full16']['bytes'],
           time.perf_counter()-wall<=360]
    result=dict(started_at=started,completed_at=datetime.now(timezone.utc).isoformat(),partition_digest=ds,
        proposal_digest=pd,receipt_digest=d,reverse_digest=d2,banks=len(banks),candidates=n,exclusions=dict(excluded),
        numpy_version=np.__version__,partition_cpu_s=part,proposal_cpu_s=prep,bank_preparation_cpu_s=build,
        first=first,reverse=second,audit=a,reverse_audit=b,gates=gates,economic_adoption=economic(first) and economic(second),
        total_cpu_s=time.process_time()-cpu,total_wall_s=time.perf_counter()-wall,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
if __name__=='__main__':main()
