"""Frozen restricted edit driver."""
from dataclasses import replace, asdict
from pathlib import Path
import hashlib
import json
import random
import resource
import sys
import time
import numpy as np
from runtime.wsp_sequence import Program, compile_program, rollout
from runtime.wsp_patch import Edit, Patch, snapshot, apply, sparse_candidate
from tools.x455_wsp_sequence import oracle


def trace_digest(t):
    return hashlib.sha256(t.tobytes()).hexdigest()


def check_trace(w,p,initial,seq,loops):
    trace,_=rollout(w,initial,seq,loops)
    expected=np.array(oracle(p.table,initial,seq,loops,p.capacity),dtype=w.q.dtype)
    return trace_digest(trace),bool(np.array_equal(trace,expected))


def blocked(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def main(folder):
    start,cpu=time.perf_counter(),time.process_time()
    rng=random.Random(4562026)
    rows=[]
    times=dict(source=0.,compile=0.,sparse=0.,checked=0.)
    for i in range(16):
        s,a,c=2+i%7,2+i%5,16+i%5
        p=Program(tuple(tuple(rng.randrange(s) for _ in range(a)) for _ in range(s)),rng.randrange(s),c)
        edits=tuple(Edit(j//a,j%a,p.table[j//a][j%a],(p.table[j//a][j%a]+1)%s)
                    for j in rng.sample(range(s*a),2))
        seqs=[tuple(rng.randrange(a) for _ in range(n)) for n in (0,1,2,4,8,c)]
        for dtype in (np.float64,np.float32,np.float16):
            old=snapshot(p,dtype)
            patch=Patch(old.identity(),edits)
            t=time.process_time()
            tab=[list(r) for r in p.table]
            for e in edits: tab[e.state][e.symbol]=e.new
            target=Program(tuple(tuple(r) for r in tab),p.initial,c)
            times['source']+=time.process_time()-t
            t=time.process_time(); complete=compile_program(target,dtype)
            times['compile']+=time.process_time()-t
            t=time.process_time(); candidate=sparse_candidate(old,patch)
            times['sparse']+=time.process_time()-t
            t=time.process_time(); new=apply(old,patch)
            times['checked']+=time.process_time()-t
            inv=Patch(new.identity(),tuple(Edit(e.state,e.symbol,e.new,e.old) for e in edits))
            restored=apply(new,inv)
            exact_candidate=apply(old,patch,candidate).identity()==new.identity()
            changed=np.argwhere(old.weights.second!=new.weights.second).tolist()
            controls={}
            e=edits[0]
            bads={'stale':Patch('0'*64,edits),'wrong_old':Patch(patch.base,(replace(e,old=e.new),)),
                  'duplicate':Patch(patch.base,(e,e)),'conflict':Patch(patch.base,(e,replace(e,new=e.old))),
                  'eos':Patch(patch.base,(replace(e,symbol=a),)),'bounds':Patch(patch.base,(replace(e,state=s),)),
                  'bool':Patch(patch.base,(replace(e,state=True),)),'noop':Patch(patch.base,(replace(e,new=e.old),)),
                  'empty':Patch(patch.base,())}
            for name,bad in bads.items(): controls[name]=blocked(lambda: apply(old,bad))
            q=candidate.q.copy();q[0,0]=1
            second=candidate.second.copy();second[-1,0]=1
            controls['extra_q']=blocked(lambda:apply(old,patch,replace(candidate,q=q)))
            controls['extra_second']=blocked(lambda:apply(old,patch,replace(candidate,second=second)))
            controls['bad_base']=blocked(lambda:apply(replace(old,weights=replace(old.weights,q=q)),patch))
            controls['replay']=blocked(lambda:apply(restored,patch))
            frozen=[]
            for snap in (old,new,restored):
                for tensor in snap.weights.tensors():
                    frozen.append(blocked(lambda:tensor.setflags(write=True)))
            traces=[]
            for tag,snap in (('old',old),('new',new),('restored',restored)):
                for st in range(s):
                    for sym in range(a+1):
                        seq=() if sym==a else (sym,)
                        h,ok=check_trace(snap.weights,snap.program,st,seq,1)
                        traces.append([tag,'finite',st,list(seq),1,h,ok])
                for seq in seqs:
                    loops=2*(len(seq)+1)
                    h,ok=check_trace(snap.weights,snap.program,p.initial,seq,loops)
                    traces.append([tag,'seq',p.initial,list(seq),loops,h,ok])
            rows.append(dict(program=i,dtype=np.dtype(dtype).name,table=p.table,initial=p.initial,capacity=c,
                edits=[asdict(x) for x in edits],target=new.program.table,changed=changed,
                digests=[x.weights.digest() for x in (old,new,restored)],
                identities=[x.identity() for x in (old,new,restored)],
                same_other=all(x.tobytes()==y.tobytes() for x,y in zip(old.weights.tensors()[:-1],new.weights.tensors()[:-1])),
                complete_match=new.weights.digest()==complete.digest(),candidate_match=exact_candidate,
                immutable=all(frozen),controls=controls,traces=traces,
                dense_bytes=sum(x.nbytes for x in old.weights.tensors()),
                changed_scalar_bytes=4*np.dtype(dtype).itemsize))
    output=Path(folder);output.mkdir(parents=True,exist_ok=True)
    payload=json.dumps(rows,separators=(',',':'),sort_keys=True).encode()
    (output/'receipts.json').write_bytes(payload)
    metrics=dict(transactions=len(rows),reversals=len(rows),finite=sum(t[1]=='finite' for r in rows for t in r['traces']),
        sequences=sum(t[1]=='seq' for r in rows for t in r['traces']),exact=sum(t[-1] for r in rows for t in r['traces']),
        controls=sum(sum(r['controls'].values()) for r in rows),times_cpu_s=times,
        dense_bytes=[min(r['dense_bytes'] for r in rows),max(r['dense_bytes'] for r in rows)],
        changed_scalar_bytes=[min(r['changed_scalar_bytes'] for r in rows),max(r['changed_scalar_bytes'] for r in rows)],
        digest=hashlib.sha256(payload).hexdigest(),cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-start,
        peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (output/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
    print(json.dumps(metrics))


if __name__=='__main__': main(sys.argv[1])
