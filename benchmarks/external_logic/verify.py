"""Cross-check with independent SymPy DPLL2 via Boolean formulas; audit witnesses."""
import argparse
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import sys
from sympy import symbols,And,Or,Not
from sympy.logic.inference import satisfiable

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from src.external_logic import compile_single_entity
from benchmarks.external_logic.evaluate import STARTS,COUNT,KINDS


def oracle(n,clauses):
    xs=symbols(f"x1:{n+1}")
    return satisfiable(And(*(Or(*(xs[abs(x)-1] if x>0 else Not(xs[abs(x)-1]) for x in c)) for c in clauses)),algorithm="dpll2") is not False


def check_witness(n,clauses,w,expected):
    if not expected:
        assert w is None
        return
    assert w is not None and set(map(int,w))==set(range(1,n+1))
    vals={int(k):v for k,v in w.items()}
    assert all(type(v) is bool for v in vals.values())
    assert all(any(vals[abs(x)] if x>0 else not vals[abs(x)] for x in c) for c in clauses)


def check_pair(n,cs,lit,rows,c):
    assert len(rows)==2
    pair=[]
    for side,r in zip((lit,-lit),rows):
        formula=cs+((side,),)
        expected=oracle(n,formula)
        assert type(r["sat"]) is bool and r["sat"]==expected
        assert r["nodes"]>=1
        check_witness(n,formula,r["witness"],expected)
        if r["cheap"] is not None:
            assert type(r["cheap"]) is bool and r["cheap"]==expected
            check_witness(n,formula,r["cheap_witness"],expected)
            c["cheap_side_decided"]+=1
        else:
            assert r["cheap_witness"] is None
        c["formula_sides"]+=1
        c["dpll_nodes"]+=r["nodes"]
        c["cheap_ns"]+=r["cheap_ns"]
        c["dpll_ns"]+=r["dpll_ns"]
        pair.append(expected)
    c["cheap_full_decided"]+=all(r["cheap"] is not None for r in rows)
    c["any_search"]+=any(r["nodes"]>1 for r in rows)
    return tuple(pair)


def label(pair):
    # independent table (theory + not-Q, theory + Q)
    return {(False,True):"true",(True,False):"false",(True,True):"unknown",(False,False):"inconsistent"}[pair]


def verify(report,data,controls=True):
    # Independent file framing and DIMACS extraction; compiler for text is shared,
    # so SymPy is independent of Boolean solving, not natural language translation.
    metrics={k:Counter() for k in ("ordinary","hard","hard_text")}
    records={(r["kind"],r["line"]):r for r in report["rows"]}
    assert len(records)==len(report["rows"])==len(STARTS)*COUNT*len(KINDS)
    for kind in KINDS:
        for first in STARTS:
            p=data/f"{kind}-{first}.jsonl"; raw=p.read_bytes()
            assert hashlib.sha256(raw).hexdigest()==report["manifest"][p.name]
            for i,line in enumerate(raw.decode().splitlines(),first):
                x=json.loads(line); r=records[kind,i]; c=metrics[kind]; c["rows"]+=1
                assert r["id"]==x["id"] and r["label"]==x["answer"] and r["source_sha"]==hashlib.sha256(line.encode()).hexdigest()
                c["label_"+x["answer"]]+=1
                raw_lines=x["meta"]["dimacs"].strip().splitlines()
                n,k=map(int,raw_lines[0].split()[2:])
                cs=tuple(tuple(map(int,z.split()[:-1])) for z in raw_lines[1:])
                assert len(cs)==k and len(cs[-1])==1
                if "source_error" in r:
                    c["source_error"]+=1
                    continue
                assert (r["n"],r["clauses"])==(n,k-1)
                pair=check_pair(n,cs[:-1],cs[-1][0],r["pair"],c)
                c["inconsistent"]+=pair==(False,False)
                c["determinate"]+=pair in ((False,True),(True,False))
                c["last_is_not_query_label_match"]+=label(pair)==x["answer"]
                c["last_is_query_label_match"]+=label(pair[::-1])==x["answer"]
                c["polarity_free_label_match"]+= (pair==(True,True) and x["answer"]=="unknown") or (pair in ((False,True),(True,False)) and x["answer"] in ("true","false"))
                if kind=="hard":
                    t=metrics["hard_text"];t["rows"]+=1
                    try:
                        tn,tcs,tq=compile_single_entity(x["context"])
                    except ValueError:
                        assert "text_error" in r
                        t["parse_error"]+=1
                        continue
                    assert r["text_n"]==tn
                    tp=check_pair(tn,tcs,-tq,r["text_pair"],t)
                    t["label_match"]+=label(tp)==x["answer"]
                    t["unordered_source_match"]+=sorted(tp)==sorted(pair)
                    t["ordered_source_match"]+=tp==pair
                    t["inconsistent"]+=tp==(False,False)
    # Negative controls targeted at the solver output acceptance (not the parser).
    if controls:
        sample=next(r for r in report["rows"] if r.get("pair") and any(s["sat"] for s in r["pair"]))
        row=sample["pair"]
        try:
            check_witness(2,((1,),(2,)),{"1":True,"2":False},True)
        except AssertionError:
            pass
        else: raise AssertionError("bad witness accepted")
        try:
            check_witness(2,((1,),(2,)),{"1":True},True)
        except AssertionError:
            pass
        else: raise AssertionError("incomplete witness accepted")
        try:
            check_pair(1,(),1,[dict(sat=False,nodes=1),dict(sat=True,nodes=1)],Counter())
        except AssertionError:
            pass
        else: raise AssertionError("invented UNSAT accepted")
        try:
            check_witness(1,((1,),),{"1":True},False)
        except AssertionError:
            pass
        else: raise AssertionError("witness with UNSAT accepted")
    return {k:dict(c) for k,c in metrics.items()}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,required=True)
    p.add_argument("--run",type=Path,required=True)
    a=p.parse_args()
    report=json.loads((a.run/"report.json").read_text())
    rows=[]
    for name,sha in report["outputs"].items():
        raw=(a.run/name).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==sha
        rows.extend(json.loads(line) for line in raw.decode().splitlines())
    assert len(rows)==report["rows"]
    report["rows"]=rows
    counts=verify(report,a.data)
    print(json.dumps(counts,indent=2))
    (a.run/"summary.json").write_text(json.dumps(counts,indent=2)+"\n")
