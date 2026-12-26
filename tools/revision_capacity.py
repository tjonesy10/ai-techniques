"""X117 controlled revision/rollback capacity and noisy alias retrieval."""
import argparse, hashlib, json, resource, time
from collections import defaultdict
from pathlib import Path
import numpy as np

SEEDS=range(20261226,20261234)
LOADS=(32,64,128,256)
NOISE=(0.,.25,.75)
OBS=(1,2,4,8,16)
MATS=('coupled1','coupled25','difference','inferred')
ARMS=('exact-id','nearest','nearest-gated',*MATS,'hybrid')
def unit(x):return x/np.linalg.norm(x,axis=-1,keepdims=True)
def digest(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
def fixture(seed):
    rng=np.random.Generator(np.random.PCG64(seed))
    keys=unit(rng.normal(size=(256,64))); values=unit(rng.normal(size=(256,64)))
    for n in LOADS:
        initial=rng.choice(256,size=n,replace=False).astype(np.int64)
        noises=unit(rng.normal(size=(len(NOISE),n,64)))
        queries=np.stack([unit(keys[:n]+a*noises[i]) for i,a in enumerate(NOISE)])
        changes=[]
        for _ in range(16):
            r=rng.integers(0,255,size=n-n//4)
            changes.append(r+(r>=initial[n//4:]))
        yield n,keys,values,initial,queries,np.stack(changes)
def nearest_values(w,k,values):
    return np.argmax((k@w.T)@values.T,axis=1)
def update(w,key,new,beta):
    w+=beta*np.outer(new-w@key,key)
def add(w,key,diff):
    w+=np.outer(diff,key)
def alias_proposals(queries,k):
    dots=queries@k.T
    ranked=np.argsort(-dots,axis=1,kind='stable')
    top=ranked[:,0];gap=dots[np.arange(len(top)),top]-dots[np.arange(len(top)),ranked[:,1]]
    return top,gap
def summarize(pred,truth,alias,n):
    accepted=pred>=0;right=pred==truth;stable=np.arange(n)<n//4
    return {'correct':int(np.count_nonzero(right & accepted)),'wrong':int(np.count_nonzero(~right & accepted)),
      'abstain':int(np.count_nonzero(~accepted)),'stable_correct':int(np.count_nonzero(right & stable)),
      'edited_correct':int(np.count_nonzero(right & ~stable)),
      'wrong_identity_accepted':int(np.count_nonzero(accepted & (alias!=np.arange(n)))) if alias is not None else None}
def run_one(seed,n,keys,values,initial,queries,changes):
    keys=keys[:n];mat={p:np.zeros((64,64),dtype=np.float64) for p in MATS}
    exact=np.stack((np.arange(n,dtype=np.uint16),np.zeros(n,dtype=np.uint16)),axis=1)
    timings=defaultdict(float);wrong_old=[];current=initial.copy()
    t=time.perf_counter()
    for i,v in enumerate(initial):exact[i,1]=v
    timings['archive_write_s']+=time.perf_counter()-t
    for name,w in mat.items():
        t=time.perf_counter()
        for i,ix in enumerate(initial):
            if name=='coupled1':update(w,keys[i],values[ix],1.)
            elif name=='coupled25':update(w,keys[i],values[ix],.25)
            else:add(w,keys[i],values[ix])
        timings[name+'_write_s']+=time.perf_counter()-t
    init_m={p:w.copy() for p,w in mat.items()}
    t=time.perf_counter()
    aliases=[alias_proposals(q,keys) for q in queries]
    timings['alias_prepare_s']=time.perf_counter()-t
    snapshots=[]
    def snapshot(cycle,phase):
        current=exact[:,1].astype(np.int64);receipt={'cycle':cycle,'phase':phase,'current_sha':digest(current)}
        receipt['matrix_relative']={p:float(np.linalg.norm(w-init_m[p])/max(np.linalg.norm(init_m[p]),1e-30)) for p,w in mat.items()}
        receipt['matrix_hashes']={p:digest(w) for p,w in mat.items()}
        results=[]
        for a,q,(ids,gap) in zip(NOISE,queries,aliases,strict=True):
            pred={};ids_by_arm={}
            t=time.perf_counter();pred['exact-id']=exact[:,1].astype(np.int64);timings['exact-id_read_s']+=time.perf_counter()-t
            t=time.perf_counter();nearest=exact[ids,1].astype(np.int64);pred['nearest']=nearest;timings['nearest_read_s']+=time.perf_counter()-t
            t=time.perf_counter();pred['nearest-gated']=np.where(gap>=.10,nearest,-1);timings['nearest-gated_read_s']+=time.perf_counter()-t
            ids_by_arm['nearest']=ids;ids_by_arm['nearest-gated']=ids
            for name,w in mat.items():
                t=time.perf_counter();pred[name]=nearest_values(w,q,values);timings[name+'_read_s']+=time.perf_counter()-t
            t=time.perf_counter();pred['hybrid']=np.where((gap>=.10)&(pred['difference']==nearest),nearest,-1);timings['hybrid_read_s']+=time.perf_counter()-t
            ids_by_arm['hybrid']=ids
            results.append({'noise':a,'alias_ids':ids.tolist(),'alias_gap':gap.tolist(),'pred':{k:pred[k].tolist() for k in ARMS},'metrics':{k:summarize(pred[k],current,ids_by_arm.get(k),n) for k in ARMS}})
        receipt['results']=results;snapshots.append(receipt)
    snapshot(0,'insert')
    for c in range(1,17):
        for phase,targets in [('changed',changes[c-1]),('rollback',initial[n//4:])]:
            old=exact[n//4:,1].copy();wrong=0
            for name,w in mat.items():
                t=time.perf_counter()
                for j,(prev,new) in enumerate(zip(old,targets,strict=True)):
                    key=keys[j+n//4]
                    if name=='coupled1':update(w,key,values[new],1.)
                    elif name=='coupled25':update(w,key,values[new],.25)
                    elif name=='difference':add(w,key,values[new]-values[prev])
                    else:
                        candidate=int(np.argmax(values@(w@key)))
                        wrong+=candidate!=int(prev);add(w,key,values[new]-values[candidate])
                timings[name+'_write_s']+=time.perf_counter()-t
            t=time.perf_counter();exact[n//4:,1]=targets;timings['archive_write_s']+=time.perf_counter()-t
            wrong_old.append({'cycle':c,'phase':phase,'wrong':wrong,'writes':len(targets)})
            if c in OBS:snapshot(c,phase)
    sizes={'matrix_bytes':mat['difference'].nbytes,'archive_bytes':exact.nbytes,'catalog_bytes':int(2*256*64*8)}
    row={'seed':seed,'n':n,'keys_sha':digest(keys),'values_sha':digest(values),'initial_sha':digest(initial),'queries_sha':digest(queries),'changes_sha':digest(changes),
         'sizes':sizes,'wrong_old':wrong_old,'snapshots':snapshots}
    return row,dict(timings)
def main(out,limit):
    st=time.perf_counter();out.mkdir(parents=True,exist_ok=True)
    timings=[]
    with (out/'receipt.jsonl').open('w') as f:
        for seed in list(SEEDS)[:limit]:
            for args in fixture(seed):
                row,t=run_one(seed,*args);f.write(json.dumps(row,separators=(',',':'))+'\n');f.flush()
                timings.append({'seed':seed,'n':row['n'],'times':t})
            print('completed seed',seed,'elapsed',round(time.perf_counter()-st,3),flush=True)
    (out/'timing.json').write_text(json.dumps({'timings':timings,'elapsed_s':time.perf_counter()-st,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--seeds',type=int,default=8);a=p.parse_args();main(a.out,a.seeds)
