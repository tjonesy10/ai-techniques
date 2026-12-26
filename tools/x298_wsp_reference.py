"""Frozen test of released LoopedWSP parity and chain checkpoints."""
import argparse, hashlib, importlib.util, json, random, resource, time
from pathlib import Path

import numpy as np

PINS = {
    'run.py':'60e7d08c0af32049b94c259d2c6ca1ee1986b5edefe8f9ba044756812b61c3af',
    'networks/parity.json':'82df645f1d3c606a5ffe7ef66fe7f245c72a949220543faeec7a7d29792761d8',
    'networks/parity.npz':'1d260717a0d7ddd9866b20aba14b8512b072d290e4564e4989e667700f635e13',
    'networks/chains.json':'cd89ec83666160ff7349c7d42a49d068f13195deeb085aa727d2d2445cefc598',
    'networks/chains.npz':'b0e3b3fd818b6b2d6311d6513cb70b6f9b93a459204e047fde54e0f53692f567',
}
def sources(path):
    for name,digest in PINS.items():
        assert hashlib.sha256((path/name).read_bytes()).hexdigest()==digest,name
    spec=importlib.util.spec_from_file_location('pinned_looped_wsp',path/'run.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def cases():
    for n in (1,2,4,8,16,32,64,128):
        for label in range(8):
            rng=random.Random(298000+n*16+label)
            bits=[rng.randrange(2) for _ in range(n)]
            if label==0:bits=[0]*n
            if label==1:bits=[1]*n
            if label>=2:bits[-1]=(label%2)^(sum(bits[:-1])%2)
            yield {'key':f'p:{n}:{label}','task':'parity','input':bits}
    for n in (2,4,8,12,16,32):
        for label in range(8):
            rng=random.Random(298100+n*16+label);ids=rng.sample(range(64),n);val=rng.randrange(100)
            steps=[[ids[0],64,val]]
            for i in range(1,n):
                prev=val; val=rng.randrange(100)
                delta=val-prev;opcode=delta if delta>=0 else 100-delta
                steps.append([ids[i],ids[i-1],opcode])
            if label%2:rng.shuffle(steps)
            yield {'key':f'c:{n}:{label}','task':'chains','input':steps+[[64,ids[-1],0]]}

def expected(task,inp):
    if task=='parity':
        if not (1<=len(inp)<=4095 and all(type(x)==int and x in (0,1) for x in inp)):raise ValueError('parity contract')
        return sum(inp)%2
    if not (2<=len(inp)<=65 and all(len(x)==3 for x in inp) and inp[-1][0]==64 and inp[-1][2]==0):raise ValueError('chain contract')
    mem={}
    for a,b,x in inp[:-1]:
        if not (0<=a<64 and 0<=b<=64 and 0<=x<200 and (b!=64 or x<100) and a not in mem):raise ValueError('chain fields')
        mem[a]=(b,x)
    q=inp[-1][1];seen=set();ops=[]
    while True:
        if q in seen or q not in mem:raise ValueError('cycle/missing')
        seen.add(q);b,v=mem[q]
        if b==64:break
        ops.append(v);q=b
    if len(seen)!=len(mem):raise ValueError('not one chain')
    for op in reversed(ops):
        v=v+op if op<100 else v-(op-100)
        if not 0<=v<100:raise ValueError('out of-range intermediate')
    return v

def dense_weights(src,name):
    with np.load(src/'networks'/f'{name}.npz',allow_pickle=False) as z:
        ds={}
        for k in z.files:
            if not k.endswith('.shape'):continue
            k=k[:-6]; shape=tuple(z[k+'.shape']);idx=z[k+'.idx'];vals=z[k+'.val']
            assert len(set(idx.tolist()))==len(idx) and np.isfinite(vals).all()
            w=np.zeros(int(np.prod(shape)));w[idx]=vals;ds[k]=w.reshape(shape)
        return ds

def dense_forward(ds,task,toks,R):
    h=ds['emb.tok'][np.array(toks)[:,0]]+ds['emb.pos'][np.arange(len(toks))] if task=='parity' else sum(ds['emb.'+f][np.asarray(toks)[:,i]] for i,f in enumerate(('lhs','rhs','opc')))
    for _ in range(R):
        q=h@ds['L0.Wq'];k=h@ds['L0.Wk'];v=h@ds['L0.Wv'];scores=q@k.T/np.sqrt(q.shape[1])
        if task=='parity':scores[np.triu_indices(len(toks),k=1)]=-np.inf
        scores=np.exp(scores-scores.max(axis=1,keepdims=True));probs=scores/scores.sum(axis=1,keepdims=True)
        h=h+(probs@v)@ds['L0.Wo'];h=h+np.maximum(h@ds['L0.W1']+ds['L0.b1'],0)@ds['L0.W2']+ds['L0.b2']
    return h[-1]@ds['out.W']+ds['out.b']

def run(src,out):
    began=time.perf_counter();cpu=time.process_time();module=sources(src)
    models={n:module.load(n) for n in ('parity','chains')};dense={n:dense_weights(src,n) for n in models}
    rows=[];timings={'exact_s':0.,'sparse_nominal_s':0.,'sparse_extended_s':0.,'dense_nominal_s':0.}
    for case in cases():
        task=case['task'];inp=case['input'];net=models[task]
        s=time.perf_counter();truth=expected(task,inp);timings['exact_s']+=time.perf_counter()-s
        toks=[[2]]+[[b] for b in inp] if task=='parity' else inp
        R=module.loops(net['cfg']['loops'],len(toks),len(toks));pred=[]
        for f in (1,2,4):
            s=time.perf_counter();z=module.forward(net,toks,0,R*f)
            timings['sparse_nominal_s' if f==1 else 'sparse_extended_s']+=time.perf_counter()-s
            assert np.isfinite(z).all()
            pred.append(int(z[-1].argmax()))
            if f==1: nominal=z[-1].copy()
        s=time.perf_counter();d=dense_forward(dense[task],task,toks,R);timings['dense_nominal_s']+=time.perf_counter()-s
        rows.append(dict(**case,truth=truth,loops=R,pred=pred,dense_pred=int(d.argmax()),max_abs_logit_delta=float(np.max(np.abs(d-nominal)))))
    bad=[('parity',[]),('parity',[2]),('parity',[0]*4096),('chains',[[0,0,1],[64,0,0]]),('chains',[[0,64,99],[1,0,1],[64,1,0]]),('chains',[[0,64,1],[64,2,0]])]
    for task,inp in bad:
        try:expected(task,inp)
        except ValueError:continue
        raise AssertionError('invalid input passed')
    out.mkdir(parents=True,exist_ok=True)
    (out/'rows.jsonl').write_text(''.join(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n' for r in rows))
    by={t:dict(count=sum(r['task']==t for r in rows),nominal=sum(r['task']==t and r['pred'][0]==r['truth'] for r in rows),fixed=sum(r['task']==t and r['pred']==[r['truth']]*3 for r in rows),dense_agree=sum(r['task']==t and r['dense_pred']==r['pred'][0] for r in rows)) for t in models}
    result=dict(by_task=by,invalid_rejections=len(bad),max_abs_logit_delta=max(r['max_abs_logit_delta'] for r in rows),timings=timings,cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-began,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,weight_counts={n:dict(total=int(sum(x.size for x in ds.values())),nonzero=int(sum(np.count_nonzero(x) for x in ds.values())),packed_bytes=(src/'networks'/f'{n}.npz').stat().st_size) for n,ds in dense.items()})
    (out/'report.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.source,a.output)
