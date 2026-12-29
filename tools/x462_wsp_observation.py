"""Source-bound incomplete observation adaptation."""
import gzip,hashlib,json,random,resource,sys,time
from pathlib import Path
import numpy as np
from runtime.wsp_hidden import Machine,words,distinguishing_word
from runtime.wsp_conformance import expansion
from runtime.wsp_observation import digest,resolve
from runtime.wsp_sequence import Program,compile_program,rollout
from tools.x461_wsp_reuse import detector,obj
MODES=('guess','passive','active','full')
PATTERNS=('0110','1001','00101','11010')
def cohort(machines,pred):
    banned=set()
    for rows in (json.loads(Path('runs/X459-dev-001/fixtures.json').read_text())['fixtures'],*[json.loads(gzip.decompress(Path(f'runs/X{k}-dev-001/receipts.json.gz').read_bytes())) for k in (460,461)]):
        for row in rows:
            m=row['teacher'];m=Machine(tuple(map(tuple,m['table'])),tuple(m['outputs']))
            banned.add(tuple(m.trace(w)[-1] for w in words(6)))
    rng=random.Random(4622026)
    return [(group,machines[idx]) for group,n in [('three',24),('four',40)] for idx in rng.sample([i for i,m in enumerate(machines) if (len(m.table)<=3)==(group=='three') and tuple(pred[i]) not in banned],n)]+[('outside',detector(p)) for p in PATTERNS]
def source(y,q,unresolved,revision=2):
    return f'Observation {q} revision {revision}: '+('unresolved' if unresolved else ('one' if y else 'zero'))+'.'
def run(path):
    path.mkdir(parents=True,exist_ok=True);start=time.process_time();wall=time.perf_counter()
    machines,pred,packed,_=expansion();qs=words(6);build=time.process_time()-start
    cases=cohort(machines,pred);records=[];groups={};controls=0;compile_cpu=0.
    for i,(group,t) in enumerate(cases):
        rng=random.Random(4629000+i);truth=np.array([t.trace(w)[-1] for w in qs]);unresolved=[rng.random()<.15 for q in qs];guesses=[int(y)^(rng.random()<.2) for y in truth]
        order=list(range(127));rng.shuffle(order);panel=[tuple(rng.randrange(2) for _ in range(n)) for n in (8,12,16,24) for _ in range(2)]
        sources=[source(y,q,unresolved[q]) for q,y in enumerate(truth)];manifest={q:digest(x) for q,x in enumerate(sources)}
        r=dict(index=i,group=group,teacher=obj(t),sources=sources,manifest=manifest,guesses=guesses,order=order,panel=panel,arms={})
        for q in order[:8]:
            malformed='Observation '+str(q)+' revision 2: maybe.'
            invalid=[source(1-truth[q],q,False,1),sources[(q+1)%127],sources[q]+' ',malformed]
            for j,v in enumerate(invalid):
                testmanifest=manifest if j!=3 else {q:digest(v)}
                assert resolve(q,v,testmanifest) is None
                controls+=1
        for mode in MODES:
            begin=time.process_time();ids=np.arange(len(pred));trail=[]
            if mode=='guess':
                used=order[:32];e=np.count_nonzero(pred[:,used]!=np.array(guesses)[used],axis=1);ids=np.array([int(e.argmin())])
                trail=[[q,int(guesses[q]),None] for q in used]
            else:
                for j in range(127 if mode=='full' else 32):
                    if mode=='active':
                        if len(ids)<=1:break
                        ones=pred[ids].sum(axis=0).astype(int);split=np.minimum(ones,len(ids)-ones)
                        for q,_,_ in trail:split[q]=0
                        q=int(split.argmax())
                        if not split[q]:break
                    else:q=order[j]
                    allowed=resolve(q,sources[q],manifest)
                    assert allowed is not None
                    mask=sum(1<<y for y in allowed)
                    if len(allowed)==1:ids=ids[pred[ids,q]==next(iter(allowed))]
                    trail.append([q,mask,len(ids)])
            cand=machines[int(ids[0])] if len(ids)==1 else None
            witness=distinguishing_word(cand,t) if cand else None
            if len(ids):
                n=pred[ids].sum(axis=0);answers=[int(x==len(ids)) if x in (0,len(ids)) else None for x in n]
            else:answers=[None]*127
            elapsed=time.process_time()-begin
            s=groups.setdefault(group,{}).setdefault(mode,dict(correct=0,false=0,hold=0,queries=0,symbols=0,ambiguous=0,covered=0,wrong=0,cpu_s=0.))
            s['correct']+=cand is not None and witness is None;s['false']+=witness is not None;s['hold']+=cand is None;s['queries']+=len(trail);s['symbols']+=sum(len(qs[q]) for q,_,_ in trail);s['ambiguous']+=sum(mask==3 for _,mask,_ in trail) if mode!='guess' else 0;s['covered']+=sum(x is not None for x in answers);s['wrong']+=sum(int(x is not None and x!=y) for x,y in zip(answers,truth));s['cpu_s']+=elapsed
            neural=[]
            if mode=='active' and cand:
                b=time.process_time();table=cand.table if len(cand.table)>1 else (cand.table[0],cand.table[0]);outputs=cand.outputs if len(cand.outputs)>1 else cand.outputs*2
                weights=compile_program(Program(table,0,24),np.float32)
                for w in panel:
                    tr,_=rollout(weights,0,w,len(w));states=tr[:,:len(table)]
                    # Require exact one-hot states rather than just argmax agreement.
                    assert np.all((states==0)|(states==1)) and np.all(states.sum(axis=1)==1)
                    bits=[outputs[j] for j in np.argmax(states,axis=1)]
                    assert bits==list(cand.trace(w))
                    neural.append(bits)
                compile_cpu+=time.process_time()-b
            r['arms'][mode]=dict(candidate=obj(cand) if cand else None,left=len(ids),witness=witness,answers=answers,trail=trail,neural=neural)
        records.append(r)
    raw=(json.dumps(records,sort_keys=True,separators=(',',':'))+'\n').encode();(path/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    score=dict(groups=groups,bank_sha256=hashlib.sha256(packed.tobytes()).hexdigest(),cases=len(cases),controls=controls,receipt_sha256=hashlib.sha256(raw).hexdigest(),compile_cpu_s=compile_cpu,build_cpu_s=build,cpu_s=time.process_time()-start,wall_s=time.perf_counter()-wall,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (path/'score.json').write_text(json.dumps(score,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]))
