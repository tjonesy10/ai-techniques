"""Frozen X455 driver and independent classical oracle."""
from dataclasses import replace
import hashlib
import io
import json
from pathlib import Path
import random
import resource
import sys
import time
import numpy as np
from runtime.wsp_sequence import Program, compile_program, rollout, step, encode


def oracle(table, initial, sequence, loops, capacity):
    """Classical reference: independently simulate each step, not tensors."""
    state, cursor, halted = initial, 0, 0
    rows = [(state,cursor,halted)]
    for _ in range(loops):
        if cursor < len(sequence):
            state = table[state][sequence[cursor]]
            cursor += 1
        else:
            halted = 1
        rows.append((state,cursor,halted))
    result = []
    for st,pos,stop in rows:
        result.append([int(i==st) for i in range(len(table))] +
                      [int(i==pos) for i in range(capacity+1)]+[stop])
    return result


def controls():
    base = Program(((0,1),(1,0)),0,2)
    w = compile_program(base)
    bad = [
        lambda: Program(((0,1),(1,)),0,2),
        lambda: Program(((0,2),(1,0)),0,2),
        lambda: Program(((0,True),(1,0)),0,2),
        lambda: Program(base.table,2,2),
        lambda: Program(base.table,0,0),
        lambda: rollout(w,0,(0,1,0),1),
        lambda: rollout(w,0,(2,),1),
        lambda: rollout(w,0,(0,),-1),
    ]
    rejected = 0
    for fn in bad:
        try:
            fn()
        except ValueError:
            rejected += 1
    return rejected


def main(output):
    start, cpu = time.perf_counter(),time.process_time()
    rng = random.Random(4552026)
    rows, finite, mutant = [], [], []
    times = {"compile":0., "neural_rollout":0., "classical_trace":0.}
    storage = []
    for i in range(12):
        s,a = 2+i%7,2+i%5
        table = tuple(tuple(rng.randrange(s) for _ in range(a)) for _ in range(s))
        initial = rng.randrange(s)
        program = Program(table,initial,64)
        sequences = []
        for length in (0,1,2,8,32,64):
            symbol = rng.randrange(a)
            sequences.extend([(symbol,)*length,tuple(rng.randrange(a) for _ in range(length))])
        refs = []
        for seq in sequences:
            t = time.process_time()
            refs.append(np.array(oracle(table,initial,seq,2*(len(seq)+1),64),dtype=np.int8))
            times["classical_trace"] += time.process_time()-t
        for dtype in (np.float64,np.float32,np.float16):
            t = time.process_time()
            w = compile_program(program,dtype)
            times["compile"] += time.process_time()-t
            packed = io.BytesIO()
            np.savez_compressed(packed,*w.tensors())
            storage.append({"program":i,"dtype":np.dtype(dtype).name,"digest":w.digest(),
                            "dense_bytes":sum(x.nbytes for x in w.tensors()),
                            "packed_bytes":packed.tell(),"slots":sum(x.size for x in w.tensors()),
                            "nonzeros":sum(int(np.count_nonzero(x)) for x in w.tensors())})
            for st in range(s):
                for sym in range(a+1):
                    seq = () if sym==a else (sym,)
                    trace,_ = rollout(w,st,seq,1)
                    target = oracle(table,st,seq,1,64)
                    finite.append({"program":i,"dtype":np.dtype(dtype).name,"state":st,"symbol":sym,
                                   "exact":bool(np.array_equal(trace,target))})
            for j,(seq,ref) in enumerate(zip(sequences,refs)):
                t = time.process_time()
                trace,margins = rollout(w,initial,seq,2*(len(seq)+1))
                times["neural_rollout"] += time.process_time()-t
                err=float(np.max(np.abs(trace.astype(float)-ref)))
                rows.append({"program":i,"case":j,"dtype":np.dtype(dtype).name,"table":table,
                             "initial":initial,"sequence":seq,"exact":bool(np.array_equal(trace,ref)),
                             "halt_ok":bool(np.all(trace[:len(seq)+1,-1]==0) and np.all(trace[len(seq)+1:,-1]==1)),
                             "fixed":bool(np.all(trace[len(seq)+1:]==trace[len(seq)+1])),
                             "max_error":err,"min_margin":min(margins),
                             "trace": [[int(np.argmax(x[:s])),int(np.argmax(x[s:s+65])),float(x[-1])] for x in trace],
                             "trace_sha256":hashlib.sha256(trace.tobytes()).hexdigest()})
            if dtype == np.float64:
                seq=sequences[2]
                ref=refs[2]
                changed = w.second.copy()
                idx=initial*(a+1)+seq[0]
                changed[idx,:s]=0
                changed[idx,(table[initial][seq[0]]+1)%s]=1
                moved = w.second.copy()
                idx=s*(a+1)
                moved[idx,s:s+65]=0
                moved[idx,s]=1
                for label,model in [
                    ("state",replace(w,second=changed)),("cursor",replace(w,second=moved)),
                    ("query",replace(w,q=np.zeros_like(w.q)))]:
                    trace,_=rollout(model,initial,seq,4)
                    mutant.append({"program":i,"mutation":label,"rejected":not np.array_equal(trace,ref)})
    invalid=controls()
    receipt={"rows":rows,"finite":finite,"mutants":mutant,"invalid_rejected":invalid}
    output.mkdir(parents=True,exist_ok=True)
    raw=json.dumps(receipt,sort_keys=True,separators=(",",":")).encode()
    (output/"receipts.json").write_bytes(raw)
    metrics={"cases":len(rows)//3,"rollouts":len(rows),
             "by_dtype":{d:{"exact":sum(r["exact"] for r in rows if r["dtype"]==d),
                            "count":sum(r["dtype"]==d for r in rows),
                            "min_margin":min(r["min_margin"] for r in rows if r["dtype"]==d),
                            "max_error":max(r["max_error"] for r in rows if r["dtype"]==d)} for d in ("float64","float32","float16")},
             "finite_checked":len(finite),"finite_exact":sum(r["exact"] for r in finite),
             "mutations_rejected":sum(r["rejected"] for r in mutant),"invalid_rejected":invalid,
             "times_cpu_s":times,"storage":storage,"wall_s":time.perf_counter()-start,
             "cpu_s":time.process_time()-cpu,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
             "trace_digest":hashlib.sha256(raw).hexdigest(),
             "gates":{"cohort":len(rows)==432,
                      "full_trace":all(r["exact"] and r["fixed"] for r in rows),
                      "halt_margin":all(r["halt_ok"] and r["min_margin"]>.9 for r in rows),
                      "finite":all(r["exact"] for r in finite),
                      "controls":len(mutant)==36 and all(r["rejected"] for r in mutant) and invalid==8}}
    (output/"metrics.json").write_text(json.dumps(metrics,indent=2)+"\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
