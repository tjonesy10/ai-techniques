"""Run the frozen evidence-to-program experiment; synthetic authority only."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import random
import resource
import sys
import time
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.wsp_induction import Evidence, probe_active
from runtime.wsp_sequence import compile_program, rollout

DTYPES = ('float64','float32','float16')
POLICIES = ('partial','passive','active','complete')
def fixture():
    rng = random.Random(4582026)
    for index in range(24):
        n,a=rng.randint(3,6),rng.randint(3,5)
        truth=tuple(tuple(rng.randrange(n) for _ in range(a)) for _ in range(n))
        cells=[(s,z) for s in range(n) for z in range(a)]
        rng.shuffle(cells)
        obs=[]
        for i,(s,z) in enumerate(cells[:len(cells)*3//4]):
            true=truth[s][z]
            if i<len(cells)//2:
                obs.extend([(s,z,true)]*(1+i%2))
            else:
                false=(true+rng.randint(1,n-1))%n
                rows=[(s,z,true)]+[(s,z,false)]*(1+i%2)
                rng.shuffle(rows)
                obs.extend(rows)
        dev=[tuple(0 if i<4 and rng.random()<.6 else rng.randrange(a)
                   for _ in range(rng.randint(4,12))) for i in range(8)]
        test=[tuple(rng.randrange(a) for _ in range(length))
              for length in (1,4,16,32) for _ in range(3)]
        passive=list(Evidence(n,a,tuple(obs)).unresolved())
        rng.shuffle(passive)
        yield dict(index=index,truth=truth,observations=obs,development=dev,test=test,passive_order=passive)


def walk(table, seq, unknown=None):
    states=[0]
    for symbol in seq:
        state=states[-1]
        states.append(unknown if unknown is not None and state==unknown else table[state][symbol])
    return states


def naive(n,a,obs,mode):
    rows={}
    for s,z,t in obs:
        rows.setdefault((s,z),[]).append(t)
    def cell(s,z):
        vals=rows.get((s,z),[s])
        if mode=='latest':return vals[-1]
        count=Counter(vals)
        return min(count,key=lambda x:(-count[x],x))
    return tuple(tuple(cell(s,z) for z in range(a)) for s in range(n))


def digest(t):
    return hashlib.sha256(t.tobytes()).hexdigest()


def run(output):
    output.mkdir(parents=True,exist_ok=True)
    started=time.perf_counter(); cpu=time.process_time()
    stats=dict()
    records=[]
    for f in fixture():
        truth=f['truth'];n,a=len(truth),len(truth[0]);obs=tuple(f['observations'])
        original=Evidence(n,a,obs)
        for policy in ('latest','majority')+POLICIES:
            t0=time.process_time()
            evidence=original
            if policy in POLICIES:
                budget=0 if policy=='partial' else len(original.unresolved()) if policy=='complete' else 4
                for i in range(min(budget,len(original.unresolved()))):
                    cell=probe_active(evidence,f['development']) if policy=='active' else f['passive_order'][i]
                    evidence=evidence.confirm(cell,truth[cell[0]][cell[1]])
                table=evidence.table()
            else:table=naive(n,a,obs,policy)
            s=stats.setdefault(policy,dict(correct=0,wrong=0,holds=0,prefix=0,queries=0,
                direct_cpu=0.,induction_cpu=0.,compile_cpu=0.,neural_cpu=0.,weight_bytes=0,traces=0))
            s['induction_cpu']+=time.process_time()-t0
            s['queries']+=len(evidence.confirmations)
            weights={}
            if policy in POLICIES:
                t0=time.process_time()
                for d in DTYPES:
                    weights[d]=compile_program(evidence.program(),np.dtype(d))
                    s['weight_bytes']+=sum(x.nbytes for x in weights[d].tensors())
                s['compile_cpu']+=time.process_time()-t0
            for j,seq in enumerate(f['test']):
                t0=time.process_time()
                pred=walk(table,seq,n)
                s['direct_cpu']+=time.process_time()-t0
                target=walk(truth,seq)
                status='hold' if n in pred else 'correct' if pred==target else 'wrong'
                s[{'hold':'holds','correct':'correct','wrong':'wrong'}[status]]+=1
                prefix=0
                for x,y in zip(pred[1:],target[1:]):
                    if x!=y:break
                    prefix+=1
                s['prefix']+=prefix
                rec=dict(index=f['index'],case=j,policy=policy,confirmed=evidence.confirmations,
                         pred=pred,status=status,prefix=prefix,hashes={})
                for d,w in weights.items():
                    t0=time.process_time()
                    trace,_=rollout(w,0,seq,2*(len(seq)+1))
                    s['neural_cpu']+=time.process_time()-t0
                    # Store numerical traces as actual readouts; independent reconstruction checks every component.
                    rec['hashes'][d]=digest(trace)
                    rec.setdefault('readouts',{})[d]=[
                        [int(np.argmax(row[:n+1])),int(np.argmax(row[n+1:-1])),int(row[-1])]
                        for row in trace]
                    s['traces']+=1
                records.append(rec)
    fixtures=list(fixture())
    (output/'fixtures.json').write_text(json.dumps(fixtures,separators=(',',':'))+'\n')
    (output/'receipts.jsonl').write_text(''.join(json.dumps(x,separators=(',',':'))+'\n' for x in records))
    (output/'score.json').write_text(json.dumps(dict(policies=stats,wall_s=time.perf_counter()-started,
        cpu_s=time.process_time()-cpu,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2)+'\n')


if __name__=='__main__':
    run(Path(sys.argv[1]))
