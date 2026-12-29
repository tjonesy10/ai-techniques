"""Frozen heldout typed binding stack execution, no language parsing."""
from dataclasses import replace
import json
import random
from pathlib import Path
import resource
import time
import sys
import numpy as np
from runtime.wsp_binding_stack import *
from tools.audit_x477_binding_stack import oracle,digest

CAP, ANCHORS, PREDS = 24,128,16
def fixtures(seed):
    rng=random.Random(seed)
    rows=[]
    for depth in (1,4,12,24):
        for _ in range(32):
            events=iter(rng.sample(range(1,ANCHORS+1),2*depth))
            tape=[]
            for j in range(depth):
                tape.append([0 if j==0 or rng.randrange(2) else 1,next(events),rng.randint(1,PREDS),0])
                if tape[-1][0]==0: tape[-1][3]=rng.randint(1,ANCHORS)
                if rng.randrange(2): tape.append([2,0,0,rng.randint(1,ANCHORS)])
            for j in range(depth-1,-1,-1):
                # Exercise sibling reuse after a nested frame returns.
                if j<depth-1:
                    tape.extend([[1,next(events),rng.randint(1,PREDS),0],[3,0,0,rng.randint(1,ANCHORS)],[4,0,0,0]])
                tape.extend([[3,0,0,rng.randint(1,ANCHORS)],[4,0,0,0]])
            rows.append({"depth":depth,"tape":tape,"kind":"valid"})
            # Independently invalid token, root, unbalanced, duplicate role/event, wrong literal.
            bad=[x[:] for x in tape]
            k=len(rows)//2%6
            if k==0: bad[0][0]=1; bad[0][3]=0
            elif k==1: bad.pop()
            elif k==2: bad.insert(0,[4,0,0,0])
            elif k==3: bad.insert(-1,[3,0,0,1])
            elif k==4: bad[0][2]=PREDS+1
            else: bad.insert(1,[0,bad[0][1],1,1])
            rows.append({"depth":depth,"tape":bad,"kind":"invalid"})
    return rows

def decode(state,out):
    d,s=state
    def ids(a):
        if not np.all((a==0)|(a==1)) or np.any(a.sum(axis=-1)>1): raise ValueError("nonexclusive")
        return np.where(a.sum(axis=-1)==1,a.argmax(axis=-1)+1,0)
    dep=ids(d)-1
    st=ids(s)
    outs=np.stack([ids(a) for a in out],axis=1)
    rows=[]
    for j,k in enumerate(dep):
        if k<0 or np.any(st[j,0]) or np.any(st[j,k+1:]) or np.any(st[j,1:k+1]==0):
            raise ValueError("invalid stack")
        rows.append([int(k),st[j,1:k+1].tolist(),outs[j].tolist()])
    return rows

def execute(w,tapes,length,times):
    t=time.process_time()
    padded=[v+[[PAD,0,0,0]]*(length-len(v)) for v in tapes]
    enc=encode(padded,w)
    state=initial(len(tapes),w)
    times["encode"]+=time.process_time()-t
    histories=[[] for _ in tapes]
    for j in range(length):
        t=time.process_time()
        state,out=step(w,state,tuple(x[:,j] for x in enc))
        times["forward"]+=time.process_time()-t
        t=time.process_time()
        try: decoded=decode(state,out)
        except ValueError:
            return ["invalid"]*len(tapes)
        for h,d in zip(histories,decoded): h.append(d)
        times["decode"]+=time.process_time()-t
    return [digest(h) for h in histories]

def main(path,seed):
    cpu=time.process_time()
    rows=fixtures(seed)
    times={k:0. for k in ("compile","admission","encode","forward","decode","exact","mutants")}
    storage={}
    for r in rows:
        t=time.process_time()
        r["admitted"]=admissible(r["tape"],CAP,ANCHORS,PREDS)
        times["admission"]+=time.process_time()-t
        r.update(cap=CAP,anchors=ANCHORS,predicates=PREDS,padding=0,traces={})
    for dtype in (np.float32,np.float16):
        name=np.dtype(dtype).name
        t=time.process_time()
        w=compile_stack(CAP,ANCHORS,PREDS,dtype)
        times["compile"]+=time.process_time()-t
        storage[name]={"weights_bytes":sum(a.nbytes for a in (w.up,w.down,w.keys,w.roles,w.selectors)),
                       "state_bytes_per_case":sum(a.nbytes for a in initial(1,w))}
        for depth in (1,4,12,24):
            subset=[r for r in rows if r["admitted"] and r["depth"]==depth]
            for offset in range(0,len(subset),8):
                batch=subset[offset:offset+8]
                tapes=[r["tape"] for r in batch]
                length=max(map(len,tapes))+5
                for r in batch:r["padding"]=length-len(r["tape"])
                results=execute(w,tapes,length,times)
                for r,h in zip(batch,results):r["traces"][name]=h
        # Mutants are independent of candidate outputs; use first deeper valid case.
        r=next(r for r in rows if r["admitted"] and r["depth"]==12)
        mutants={"flat_attention":replace(w,keys=np.zeros_like(w.keys)),
                 "no_pop":replace(w,down=np.zeros_like(w.down)),
                 "swap_roles":replace(w,roles=w.roles[:,::-1].copy()),
                 "no_inheritance":replace(w,selectors=w.selectors.copy())}
        mutants["no_inheritance"].selectors[INHERIT]=[1,0,0,0,0]
        t=time.process_time()
        for key,m in mutants.items():
            dummy={k:0. for k in ("encode","forward","decode")}
            h=execute(m,[r["tape"]],len(r["tape"])+r["padding"],dummy)[0]
            r.setdefault("mutants",{})[name+"|"+key]=h
        times["mutants"]+=time.process_time()-t
    # Batch exact integer baseline, same complete trace and hashing contract.
    t=time.process_time()
    for _ in range(16):
        for r in rows:
            ref=oracle(r["tape"],CAP,ANCHORS,PREDS,r["padding"])
            if ref is not None:r["traces"]["exact"]=digest(ref)
    times["exact"]=(time.process_time()-t)/16
    path.mkdir(parents=True,exist_ok=True)
    result=json.dumps(rows,sort_keys=True,separators=(",",":"))
    (path/"receipts.json").write_text(result)
    (path/"timing.json").write_text(json.dumps({"cpu_s":time.process_time()-cpu,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"times":times,"storage":storage},sort_keys=True))
if __name__=="__main__":
    main(Path(sys.argv[1]),int(sys.argv[2]))
