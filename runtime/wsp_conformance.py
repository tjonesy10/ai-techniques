"""Exact bounded conformance checking for resettable binary Moore machines."""
from itertools import product
import numpy as np
from runtime.wsp_hidden import Machine, words

def canonical_tables(n):
    """Every reachable n-state graph has exactly one BFS/shortlex numbering."""
    for row in product(range(n),repeat=2*n):
        high=0
        for i,v in enumerate(row):
            if i//2>high or v>high+1:
                break
            high=max(high,v)
        else:
            if high==n-1:
                yield row

def expansion():
    """Reachable 1..4 states, uniform distinct observable behavior classes.
    Words up to six distinguish inequivalent <=4 state machines: combined
    partition refinement starts with two output classes and must stabilize
    or separate initial states within at most (4+4)-2 refinements.
    """
    queries=words(6); tables=[]; outputs=[]; sigs=[]
    for n in range(1,5):
        trans=np.asarray(list(canonical_tables(n)),dtype=np.uint8)
        t=len(trans); ids=np.arange(t)
        states=np.empty((t,len(queries)),dtype=np.uint8)
        states[:,0]=0
        for q in range(1,len(queries)):
            parent=(q-1)//2; symbol=(q-1)%2
            states[:,q]=trans[ids,2*states[:,parent]+symbol]
        for out in product((0,1),repeat=n):
            predictions=np.asarray(out,dtype=np.uint8)[states]
            sigs.append(np.packbits(predictions,axis=1))
            tables.extend(tuple(map(int,row)) for row in trans)
            outputs.extend([out]*t)
    packed=np.concatenate(sigs,axis=0)
    unique,first=np.unique(packed,axis=0,return_index=True)
    pred=np.unpackbits(unique,axis=1)[:,:len(queries)]
    machines=tuple(Machine(tuple(zip(tables[i][::2],tables[i][1::2])),outputs[i]) for i in first)
    pred.setflags(write=False)
    return machines,pred,unique,len(packed)

def validate(pred,expected,ids,probes,queries,oracle,mode,budget,order):
    """Candidate is inert until all declared competitors are excluded.
    Any observed mismatch rejects; budget exhaustion remains unknown.
    """
    remaining=ids[np.any(pred[ids]!=expected,axis=1)]
    avoid={q for q,_,_ in probes}; records=[]
    for _ in range(budget):
        if not len(remaining):
            break
        if mode=='challenge':
            diff=(pred[remaining]!=expected).sum(axis=0)
            for q in avoid: diff[q]=0
            q=int(np.argmax(diff))
            if not diff[q]: raise AssertionError("inconsistent challenge bank")
        else:
            q=next((q for q in order if q not in avoid),None)
            if q is None: break
        avoid.add(q)
        y=oracle.trace(queries[q])[-1]
        remaining=remaining[pred[remaining,q]==y]
        records.append([q,y,len(remaining)])
        if y!=expected[q]:
            return 'reject',records,len(remaining)
    return ('certify' if not len(remaining) else 'hold'),records,len(remaining)
