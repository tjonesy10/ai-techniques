"""Retrospective representability and contract mutation audit on pinned FinQA."""
import collections
import hashlib
import json
import re
import sys
import time
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

from runtime import calculation_dag as dag
from runtime.persistent_worker import hash_of

PIN = "831dbfb2e785dbc227f895ce3f24046433467aec67b09db2bd6ac7692a8a30dc"
STEP = re.compile(r"(add|subtract|multiply|divide)\(([^,()]+),\s*([^,()]+)\)")
NARROW = re.compile(r"(add|subtract|multiply)\((-?\d+),\s*(-?\d+)\)")

def adapt(row):
    q=row["qa"]
    if q.get("ann_text_rows"):
        raise dag.Hold("text_evidence")
    table=row["table"]
    cells={}
    for i, r in enumerate(table[1:],1):
        for j, s in enumerate(r[1:],1):
            if j >= len(table[0]): continue
            try:
                v,u=dag.surface(s)
                if abs(v)<=10**9:
                    cells[f"{i}:{j}"]=dag.encode(v,u)
            except dag.Hold:
                pass
    pieces=re.split(r"\),\s*",q.get("program",""))
    pieces=[p+")" for p in pieces[:-1]]+pieces[-1:]
    if not 1<=len(pieces)<=dag.MAX_STEPS:
        raise dag.Hold("steps")
    program=[]
    for p in pieces:
        m=STEP.fullmatch(p)
        if not m: raise dag.Hold("syntax_or_op")
        def arg(s):
            s=s.strip()
            if re.fullmatch(r"#\d+",s): return ["ref",int(s[1:])]
            if re.fullmatch(r"const_\d+",s): return ["const",int(s[6:])]
            if not dag.NUM.fullmatch(s): raise dag.Hold("literal")
            value=Fraction(s)
            ids=[k for k,v in cells.items() if Fraction(v[0],v[1])==value]
            if len(ids)!=1: raise dag.Hold("ambiguous_or_missing")
            if int(ids[0].split(":")[0]) not in q.get("ann_table_rows",[]):
                raise dag.Hold("non_evidence_cell")
            return ["cell",ids[0]]
        program.append([m[1],arg(m[2]),arg(m[3])])
    values=dag.run(program,cells)
    return cells, program, values

def decimal_reference(row,program):
    # Independent parser and Decimal implementation.  The program identity
    # still comes from the publisher annotation; never claim intent inference.
    with localcontext() as c:
        c.prec=80
        vals=[]
        for op,a,b in program:
            def read(x):
                k,v=x
                if k=="ref":return vals[v]
                if k=="const":return Decimal(v)
                i,j=map(int,v.split(":"));s=row["table"][i][j]
                s="".join(ch for ch in s if ch not in " $ ,\t")
                if s[0]=="(" and s[-1]==")":s="-"+s[1:-1]
                return Decimal(s)
            x,y=read(a),read(b)
            if op=="add":n=x+y
            elif op=="subtract":n=x-y
            elif op=="multiply":n=x*y
            elif op=="divide":n=x/y
            else:raise AssertionError(op)
            vals.append(n)
        return vals

def matches(row,program,values):
    ref=decimal_reference(row,program)
    with localcontext() as c:
        c.prec=80
        for d,v in zip(ref,values):
            actual=Decimal(v[0])/Decimal(v[1])
            if abs(actual-d)>Decimal("1e-65")*max(abs(d),Decimal(1)):
                return False
        return abs(ref[-1]-Decimal(str(row["qa"]["exe_ans"])))<=Decimal("0.000005")

def rehash(r,**kw):
    body={k:v for k,v in r.items() if k!="digest"}
    body.update(kw)
    return dict(body,digest=hash_of(body))

def evaluate(rows,reverse):
    t=time.process_time();wall=time.perf_counter()
    counts=collections.Counter();trace=[]
    for row in sorted(rows,key=lambda x:x["id"],reverse=reverse):
        try: cells,p,values=adapt(row)
        except dag.Hold as ex:
            counts[str(ex)]+=1;continue
        if not matches(row,p,values):
            counts["publisher_or_independent_disagreement"]+=1;continue
        counts["admitted"]+=1
        counts["multi_step"]+=len(p)>1
        counts["division"]+=any(s[0]=="divide" for s in p)
        counts["decimal_cell"]+=any(v[1]!=1 for s in p for tag,k in s[1:] if tag=="cell" for v in [cells[k]])
        counts["narrow_syntax"]+=bool(NARROW.fullmatch(row["qa"]["program"]))
        r=dag.receipt(p,cells,1)
        assert dag.accept(p,cells,1,r)
        counts["exact"]+=1
        # Correct terminal claimed alongside wrong first step, wrong operation,
        # wrong source and stale revision, all with refreshed digest.
        bad=[list(s) for s in p];bad[0][0]=next(o for o in dag.OPS if o!=p[0][0])
        alt=[list(v) for v in values];alt[0][0]+=alt[0][1]
        for mutant in (rehash(r,program=bad),rehash(r,values=alt),
                       rehash(r,source="0"*64),rehash(r,revision=0)):
            assert not dag.accept(p,cells,1,mutant)
            counts["mutants_held"]+=1
        assert not dag.accept(p,cells,2,r)
        fresh=dag.receipt(p,cells,2)
        assert dag.accept(p,cells,2,fresh) and fresh["values"]==values
        counts["revision_holds"]+=1
        counts["fresh_exact"]+=1
        trace.append([hash_of(row["id"]),r["digest"],fresh["digest"]])
    return dict(counts=dict(counts),digest=hash_of(sorted(trace)),
                cpu=time.process_time()-t,wall=time.perf_counter()-wall)

def main(src,dest):
    t=time.process_time()
    raw=Path(src).read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
    rows=json.loads(raw);assert len(rows)==1147
    setup=time.process_time()-t
    a,b=evaluate(rows,False),evaluate(rows,True);s=a["counts"];n=s.get("admitted",0)
    gates=[n>=126,s.get("multi_step",0)>=30,
           s.get("exact",0)==n and n>0,
           s.get("mutants_held",0)==4*n and n>0,
           s.get("revision_holds",0)==s.get("fresh_exact",0)==n and n>0,
           a["counts"]==b["counts"] and a["digest"]==b["digest"]]
    result=dict(input_sha256=PIN,setup_cpu=setup,replays=[a,b],gates=gates)
    Path(dest).write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main(*sys.argv[1:])
