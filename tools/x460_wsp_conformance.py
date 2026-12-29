"""Freeze before running; compare finite-family validation policies."""
from pathlib import Path
import sys,random,time,resource,json,hashlib,gzip
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from runtime.wsp_hidden import Bank,Machine,words,distinguishing_word
from runtime.wsp_conformance import expansion,validate
from tools.x459_wsp_hidden import identification

MODES=('unchecked','random4','challenge4','random8','challenge8','exhaustive','challengefull')
def obj(m):return dict(table=m.table,outputs=m.outputs)
def run(out):
    out.mkdir(exist_ok=True,parents=True)
    start=time.perf_counter();cpu=time.process_time()
    small=Bank.build(); big,pred,packed,labeled=expansion(); build=time.process_time()-cpu
    qs=words(6); lower={tuple(r) for r in small.predictions.tolist()}
    higher=[i for i,p in enumerate(pred) if tuple(p[:63]) not in lower]
    rng=random.Random(4602026)
    excluded=set(random.Random(4592026).sample(range(len(small.machines)),24))
    cases=[('three',small.machines[i]) for i in rng.sample([i for i in range(len(small.machines)) if i not in excluded],24)]
    cases += [('four',big[i]) for i in rng.sample(higher,48)]
    # saturating count of target symbol, two polarities; 4 or 5 states
    for n in (4,5):
        for symbol in (0,1):
            for flip in (0,1):
                m=Machine(tuple(tuple(min(n-1,i+(s==symbol)) for s in (0,1)) for i in range(n)),tuple(int(i==n-1)^flip for i in range(n)))
                cases.append((f'delayed{n}',m))
    summary={}; records=[]
    for i,(group,teacher) in enumerate(cases):
        mark=time.process_time(); ids,init=identification(small,teacher,'active',[],63)
        init_cpu=time.process_time()-mark
        order=list(range(127));rng.shuffle(order)
        initial='reject' if not len(ids) else 'singleton' if len(ids)==1 else 'hold'
        rep=small.machines[int(ids[0])] if initial=='singleton' else None
        witness=distinguishing_word(rep,teacher) if rep is not None else None
        viable=np.arange(len(big))
        for q,y,_ in init:
            viable=viable[pred[viable,q]==y]
        rec=dict(index=i,group=group,teacher=obj(teacher),initial=initial,init=init,candidate=obj(rep) if rep else None,witness=witness,random_order=order,results={})
        for mode in MODES:
            mark=time.process_time()
            if not rep:
                result=initial; probes=[]; remain=len(viable)
            elif mode=='unchecked':
                result='certify';probes=[];remain=None
            else:
                expected=np.array([rep.trace(w)[-1] for w in qs],dtype=np.uint8)
                budget=127 if mode in ('exhaustive','challengefull') else int(mode[-1])
                selection='challenge' if mode.startswith('challenge') else 'passive'
                result,probes,remain=validate(pred,expected,viable,init,qs,teacher,selection,budget,range(127) if mode=='exhaustive' else order)
            t=time.process_time()-mark
            rec['results'][mode]=dict(result=result,probes=probes,remaining=remain)
            stat=summary.setdefault(group,{}).setdefault(mode,dict(correct_cert=0,false_cert=0,reject=0,false_reject=0,hold=0,queries=0,symbols=0,init_queries=0,init_symbols=0,initial_singleton=0,cpu_s=0.))
            stat['queries']+=len(probes);stat['symbols']+=sum(len(qs[p[0]]) for p in probes)
            stat['init_queries']+=len(init);stat['init_symbols']+=sum(len(qs[p[0]]) for p in init)
            stat['initial_singleton']+=rep is not None;stat['cpu_s']+=t+init_cpu
            if result=='certify': stat['false_cert' if witness is not None else 'correct_cert']+=1
            elif result=='reject':
                stat['false_reject' if group=='three' else 'reject']+=1
            else: stat['hold']+=1
        records.append(rec)
    raw=(json.dumps(records,sort_keys=True,separators=(',',':'))+'\n').encode()
    (out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    stats=dict(classes=len(big),canonical_labeled=labeled,small_classes=len(small.machines),strict_four=len(higher),bank_sha256=hashlib.sha256(packed.tobytes()).hexdigest(),receipt_sha256=hashlib.sha256(raw).hexdigest(),cases=len(cases),groups=summary,build_cpu_s=build,cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/'score.json').write_text(json.dumps(stats,indent=2,sort_keys=True)+'\n')
    print(json.dumps(stats,sort_keys=True))
if __name__=='__main__':run(Path(sys.argv[1]))
