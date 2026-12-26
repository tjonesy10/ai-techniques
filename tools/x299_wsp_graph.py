"""Prospective graph checkpoint diagnostic, pinned external model."""
import argparse, hashlib, importlib.util, json, random, resource, time
from collections import deque
from pathlib import Path
import numpy as np
from tools.x298_wsp_reference import dense_weights

PINS={'run.py':'60e7d08c0af32049b94c259d2c6ca1ee1986b5edefe8f9ba044756812b61c3af',
      'networks/graph.json':'1e300c3f5b86776b0c3ba2bf9fd2117e52c1ecbcb483c2b611c2f045b26f0244',
      'networks/graph.npz':'f1eba36fb1a2cf1f628e386e6ee9782da36faf6045fbabba84956e1e4b0f2603'}

def cases():
    for n in (4,8,16,24,32):
        for seed in range(2):
            ids=random.Random(299000+n*10+seed).sample(range(64),n)
            for family in ('line','disjoint','reverse_cycle','random'):
                rng=random.Random(299100+n*10+seed)
                if family=='line': edges=list(zip(ids[:-1],ids[1:]))
                elif family=='disjoint': edges=[(ids[i],ids[i+1]) for i in range(n-1) if i!=n//2-1]
                elif family=='reverse_cycle': edges=[(ids[i],ids[(i-1)%n]) for i in range(n)]
                else: edges=rng.sample([(a,b) for a in ids for b in ids if a!=b],3*n//2)
                tokens=[[0,i,i] for i in ids]+[[1,a,b] for a,b in edges]
                for order in range(2):
                    body=[t[:] for t in tokens]
                    if order:rng.shuffle(body)
                    yield {'key':f'{n}:{seed}:{family}:{order}','n':n,'family':family,'order':order,'tokens':body+[[2,ids[0],ids[-1]]]}

def exact(tokens):
    if not (3<=len(tokens)<=4097 and all(len(t)==3 and all(type(x)==int for x in t) for t in tokens)):raise ValueError('shape')
    *body,query=tokens
    if query[0]!=2 or query[1]==query[2] or any(t[0] not in (0,1) for t in body):raise ValueError('query')
    nodes=[a for k,a,b in body if k==0]
    if not (len(set(nodes))==len(nodes) and all(0<=x<64 for x in nodes) and all(a==b for k,a,b in body if k==0)):raise ValueError('nodes')
    edges=[(a,b) for k,a,b in body if k==1]
    if len(set(edges))!=len(edges) or any(a not in nodes or b not in nodes or a==b for a,b in edges) or any(x not in nodes for x in query[1:]):raise ValueError('edges')
    links={a:[] for a in nodes}
    for a,b in edges:links[a].append(b)
    src,dst=query[1:];dist={src:0};queue=deque([src])
    while queue:
        a=queue.popleft()
        for b in links[a]:
            if b not in dist:dist[b]=dist[a]+1;queue.append(b)
    return dist.get(dst,64)

def dense_forward(weights,cfg,toks,R):
    t=np.asarray(toks);h=sum(weights['emb.'+name][t[:,i]] for i,name in enumerate(cfg['fields']))
    for _ in range(R):
        for i,heads in enumerate(cfg['layers']):
            p=f'L{i}.'
            q,k,v=(h@weights[p+s] for s in ('Wq','Wk','Wv'));qo=vo=0;outputs=[]
            for dk,dv in heads:
                scores=q[:,qo:qo+dk]@k[:,qo:qo+dk].T/np.sqrt(dk)
                exp=np.exp(scores-scores.max(axis=1,keepdims=True))
                outputs.append((exp/exp.sum(axis=1,keepdims=True))@v[:,vo:vo+dv])
                qo+=dk;vo+=dv
            h=h+np.concatenate(outputs,axis=1)@weights[p+'Wo']
            h=h+np.maximum(h@weights[p+'W1']+weights[p+'b1'],0)@weights[p+'W2']+weights[p+'b2']
    return h[-1]@weights['out.W']+weights['out.b']

def run(src,out):
    began=time.perf_counter();cpu=time.process_time()
    for name,digest in PINS.items():assert hashlib.sha256((src/name).read_bytes()).hexdigest()==digest,name
    spec=importlib.util.spec_from_file_location('pinned_graph',src/'run.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    net=mod.load('graph');ws=dense_weights(src,'graph')
    timings={key:0. for key in ('exact_s','nominal_s','extended_s','dense_s')};rows=[]
    for case in cases():
        t=case['tokens'];start=time.perf_counter();truth=exact(t);timings['exact_s']+=time.perf_counter()-start
        R=mod.loops(net['cfg']['loops'],len(t),len(t));pred=[]
        for f in (1,2,4):
            start=time.perf_counter();z=mod.forward(net,t,0,R*f)[-1];timings['nominal_s' if f==1 else 'extended_s']+=time.perf_counter()-start
            assert np.isfinite(z).all()
            pred.append(int(z.argmax()))
            if f==1:nominal=z.copy()
        start=time.perf_counter();d=dense_forward(ws,net['cfg'],t,R);timings['dense_s']+=time.perf_counter()-start
        assert np.isfinite(d).all()
        rows.append(dict(**case,truth=truth,loops=R,pred=pred,dense_pred=int(d.argmax()),max_abs_logit_delta=float(np.max(np.abs(d-nominal)))))
    bad=[[],[[0,0,0],[0,1,1],[2,0,0]],[[0,0,0],[0,0,0],[2,0,1]],[[0,0,0],[0,1,1],[1,0,2],[2,0,1]],[[0,0,0],[0,64,64],[2,0,64]]]
    for b in bad:
        try:exact(b)
        except ValueError:continue
        raise AssertionError('bad input accepted')
    out.mkdir(parents=True,exist_ok=True)
    (out/'rows.jsonl').write_text(''.join(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n' for r in rows))
    result=dict(count=len(rows),nominal=sum(r['pred'][0]==r['truth'] for r in rows),fixed=sum(r['pred']==[r['truth']]*3 for r in rows),dense_agree=sum(r['dense_pred']==r['pred'][0] for r in rows),unreachable=sum(r['truth']==64 for r in rows),unreachable_correct=sum(r['truth']==64 and r['pred'][0]==64 for r in rows),order_agree=sum(rows[i]['pred']==rows[i+1]['pred'] for i in range(0,len(rows),2)),invalid_rejections=len(bad),max_abs_logit_delta=max(r['max_abs_logit_delta'] for r in rows),timings=timings,cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-began,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,weight_counts=dict(total=int(sum(w.size for w in ws.values())),nonzero=int(sum(np.count_nonzero(w) for w in ws.values())),packed_bytes=(src/'networks/graph.npz').stat().st_size))
    (out/'report.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result,sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.source,a.output)
