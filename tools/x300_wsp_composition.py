"""Three fixed WSP modules, typed composition and deliberately wrong handoffs."""
import argparse, hashlib, json, random, resource, time
from pathlib import Path
import numpy as np
from tools.x298_wsp_reference import sources, expected
from tools.x299_wsp_graph import PINS, exact

def cases():
    for n in (4,8,16,24):
        for seed in range(12):
            rng=random.Random(300000+n*100+seed)
            source=rng.randrange(n-1)
            ids=rng.sample(range(64),5)
            vals=[rng.randrange(100) for _ in ids[:-1]]+[source]
            steps=[[ids[0],64,vals[0]]]
            for i in range(1,len(ids)):
                delta=vals[i]-vals[i-1]
                steps.append([ids[i],ids[i-1],delta if delta>=0 else 100-delta])
            rng.shuffle(steps)
            edges=[(i,i+1) for i in range(n-1)]
            if seed%3==1:edges=[e for e in edges if e[0]!=n//2]
            if seed%3==2:edges=rng.sample([(a,b) for a in range(n) for b in range(n) if a!=b],n*2)
            body=[[0,i,i] for i in range(n)]+[[1,a,b] for a,b in edges]
            rng.shuffle(body)
            yield dict(key=f'{n}:{seed}',n=n,chain=steps+[[64,ids[-1],0]],body=body,prefix=[rng.randrange(2) for _ in range(11)])
def bits(d):return [(d>>i)&1 for i in range(7)]
def graph(c,s):return c['body']+[[2,s,c['n']-1]]
def truth(c):
    a=expected('chains',c['chain']);b=exact(graph(c,a));z=expected('parity',c['prefix']+bits(b))
    return [a,b,z]
def run(src,out):
    start=time.perf_counter();cpu=time.process_time()
    for name,h in PINS.items():assert hashlib.sha256((src/name).read_bytes()).hexdigest()==h
    m=sources(src);models={k:m.load(k) for k in ('chains','graph','parity')}
    def forward(k,t):
        if k=='parity':t=[[2]]+[[b] for b in t]
        net=models[k];r=m.loops(net['cfg']['loops'],len(t),len(t))
        x=m.forward(net,t,0,r)[-1];assert np.isfinite(x).all()
        return int(x.argmax())
    def stage2(c,a):return forward('graph',graph(c,a))
    def stage3(c,b):return forward('parity',c['prefix']+bits(b))
    rows=[];timing={k:0. for k in ('exact_s','neural_s','verified_s','fault_forwards_s')}
    for c in cases():
        t=time.perf_counter();valid=truth(c);timing['exact_s']+=time.perf_counter()-t
        t=time.perf_counter();a=forward('chains',c['chain'])
        if not 0<=a<c['n']-1:clean=[a,None,None]
        else:
            b=stage2(c,a)
            clean=[a,b,stage3(c,b)] if 0<=b<=64 else [a,b,None]
        timing['neural_s']+=time.perf_counter()-t
        t=time.perf_counter()
        checked=clean==truth(c)
        timing['verified_s']+=time.perf_counter()-t
        # Fixed legal-range corruptions relative to true handoff; downstream neural execution.
        t=time.perf_counter()
        wa=(valid[0]+1)%(c['n']-1); wb=stage2(c,wa)
        wrong_graph=(valid[1]+1)%65
        faults=[[wa,wb,stage3(c,wb)],[valid[0],wrong_graph,stage3(c,wrong_graph)],[valid[0],valid[1],1-valid[2]]]
        timing['fault_forwards_s']+=time.perf_counter()-t
        rows.append(dict(**c,truth=valid,clean=clean,checked=checked,faults=faults))
    out.mkdir(parents=True,exist_ok=True)
    (out/'rows.jsonl').write_text(''.join(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n' for x in rows))
    summary=dict(count=len(rows),clean_final=sum(x['clean'][-1]==x['truth'][-1] for x in rows),
      clean_trace=sum(x['checked'] for x in rows),fault_count=3*len(rows),hidden_final=sum(f[-1]==x['truth'][-1] for x in rows for f in x['faults']),
      accepted_fault_trace=sum(f==x['truth'] for x in rows for f in x['faults']),timing=timing,
      cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/'report.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n');print(summary)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.source,a.output)
