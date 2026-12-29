"""Frozen synthetic hidden-state discovery and compilation."""
from pathlib import Path
import hashlib, json, random, resource, sys, time
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from runtime.wsp_hidden import Bank,Machine,distinguishing_word
from runtime.wsp_sequence import Program,compile_program,rollout

POLICIES=('none','passive','active','full')
DTYPES=('float64','float32','float16')
def jwrite(path,obj):
    path.write_text(json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n')
def machine_json(m):
    return dict(table=m.table,outputs=m.outputs)
def identification(bank, oracle, mode, order, budget):
    ids=bank.initial(); probes=[]
    for step in range(budget):
        if len(ids)<=1: break
        q=order[step] if mode=='passive' else bank.active(ids,[p[0] for p in probes])
        if q is None: break
        y=oracle.trace(bank.queries[q])[-1]
        ids=bank.filter(ids,q,y);probes.append([q,y,len(ids)])
    return ids,probes

def run(out):
    out.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter(); cpu=time.process_time()
    bank=Bank.build(); bank_cpu=time.process_time()-cpu
    rng=random.Random(4592026)
    chosen=rng.sample(range(len(bank.machines)),24)
    fixtures=[]; receipts=[]; totals={}
    for index,t in enumerate(chosen):
        teacher=bank.machines[t]
        tests=[tuple(rng.randrange(2) for _ in range(n)) for n in (6,12,24,32) for _ in range(3)]
        order=list(range(len(bank.queries)));rng.shuffle(order)
        fixtures.append(dict(index=index,teacher_id=t,teacher=machine_json(teacher),tests=tests,passive_order=order))
        for mode in POLICIES:
            budget={'none':0,'passive':8,'active':8,'full':63}[mode]
            mark=time.process_time()
            ids,probes=identification(bank,teacher,mode,order,budget)
            stats=totals.setdefault(mode,dict(queries=0,symbols=0,identified=0,correct=0,wrong=0,hold=0,prefix=0,guess_correct=0,guess_wrong=0,induction_cpu=0.,consensus_cpu=0.,direct_cpu=0.,compile_cpu=0.,neural_cpu=0.,readout_cpu=0.,weights_bytes=0,traces=0))
            stats['induction_cpu']+=time.process_time()-mark
            stats['queries']+=len(probes);stats['symbols']+=sum(len(bank.queries[p[0]]) for p in probes);stats['identified']+=len(ids)==1
            rec=dict(index=index,policy=mode,probes=probes,candidates=ids.tolist(),tests=[])
            weights={}
            rep=bank.machines[int(ids[0])] if len(ids) else None
            if len(ids)==1:
                mark=time.process_time()
                weights={d:compile_program(Program(rep.table,0,32),np.dtype(d)) for d in DTYPES}
                stats['compile_cpu']+=time.process_time()-mark
                stats['weights_bytes']+=sum(a.nbytes for w in weights.values() for a in w.tensors())
            for ix,word in enumerate(tests):
                truth=teacher.trace(word)
                mark=time.process_time()
                consensus=bank.consensus(ids,word)
                stats['consensus_cpu']+=time.process_time()-mark
                mark=time.process_time()
                guess=rep.trace(word) if rep else ()
                stats['direct_cpu']+=time.process_time()-mark
                verdict='hold' if len(consensus)<len(truth) else 'correct' if consensus==truth else 'wrong'
                stats[verdict]+=1
                stats['prefix']+=len(consensus)
                stats['guess_correct' if guess==truth else 'guess_wrong']+=1
                row=dict(ix=ix,consensus=consensus,guess=guess,verdict=verdict,numerical={})
                for d,w in weights.items():
                    mark=time.process_time()
                    tr,margins=rollout(w,0,word,len(word)+3)
                    stats['neural_cpu']+=time.process_time()-mark
                    mark=time.process_time()
                    bits=[rep.outputs[int(np.argmax(x[:len(rep.outputs)]))] for x in tr[:len(word)+1]]
                    stats['readout_cpu']+=time.process_time()-mark
                    row['numerical'][d]=dict(digest=hashlib.sha256(tr.tobytes()).hexdigest(),bits=bits,min_margin=min(margins))
                    stats['traces']+=1
                rec['tests'].append(row)
            receipts.append(rec)
    ood=Machine(((0,1),(1,2),(2,3),(3,3)),(0,0,0,1))
    ids,probes=identification(bank,ood,'full',[],63)
    full_ids=bank.initial()
    for qi,w in enumerate(bank.queries):full_ids=bank.filter(full_ids,qi,ood.trace(w)[-1])
    true=bank.machines[chosen[0]]; other=bank.machines[chosen[1]]
    bad_ids,bad_probes=identification(bank,other,'full',[],63)
    witness=distinguishing_word(true,other)
    controls=dict(ood=machine_json(ood),ood_adaptive_probes=probes,ood_adaptive_candidates=ids.tolist(),ood_exhaustive_candidates=full_ids.tolist(),wrong_teacher=chosen[0],false_teacher=chosen[1],wrong_probes=bad_probes,wrong_candidates=bad_ids.tolist(),wrong_witness=witness)
    jwrite(out/'fixtures.json',dict(bank_size=len(bank.machines),labeled=bank.total,fixtures=fixtures,controls=controls))
    with (out/'receipts.jsonl').open('w') as f:
        for rec in receipts:f.write(json.dumps(rec,sort_keys=True,separators=(',',':'))+'\n')
    jwrite(out/'score.json',dict(policies=totals,bank_build_cpu=bank_cpu,classes=len(bank.machines),labeled=bank.total,wall_s=time.perf_counter()-start,cpu_s=time.process_time()-cpu,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
if __name__=='__main__':run(Path(sys.argv[1]))
