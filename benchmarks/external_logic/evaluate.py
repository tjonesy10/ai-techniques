import argparse
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from src.external_logic import dimacs,cheap,solve,classification,compile_single_entity

STARTS=(101,701,1301,1901)
COUNT=128
KINDS=("ordinary","hard")


def pair(n, clauses, literal):
    formulas=[clauses+((literal,),),clauses+((-literal,),)]
    outputs=[]
    for formula in formulas:
        start=time.perf_counter_ns()
        c,w=cheap(n,formula)
        mid=time.perf_counter_ns()
        exact,model,nodes=solve(n,formula)
        end=time.perf_counter_ns()
        outputs.append(dict(cheap=c,cheap_witness=w,sat=exact,witness=model,nodes=nodes,cheap_ns=mid-start,dpll_ns=end-mid))
    return outputs


def main(data,out):
    started=datetime.now(timezone.utc).isoformat()
    rows=[]
    manifest={}
    for kind in KINDS:
        for first in STARTS:
            p=data/f"{kind}-{first}.jsonl"
            raw=p.read_bytes()
            manifest[p.name]=hashlib.sha256(raw).hexdigest()
            items=raw.decode().splitlines()
            assert len(items)==COUNT
            for i,line in enumerate(items,first):
                row=json.loads(line)
                result=dict(kind=kind,line=i,id=row["id"],label=row["answer"],source_sha=hashlib.sha256(line.encode()).hexdigest())
                try:
                    n,cs,last=dimacs(row["meta"]["dimacs"])
                    result.update(n=n,clauses=len(cs),pair=pair(n,cs,last))
                except (ValueError,TimeoutError,KeyError) as ex:
                    result.update(source_error=str(ex))
                if kind=="hard":
                    try:
                        n,cs,q=compile_single_entity(row["context"])
                        result.update(text_n=n,text_pair=pair(n,cs,-q))
                    except (ValueError,TimeoutError) as ex:
                        result.update(text_error=str(ex))
                rows.append(result)
    out.mkdir(parents=True,exist_ok=True)
    outputs={}
    for kind in KINDS:
        for first in STARTS:
            name=f"{kind}-{first}.jsonl"
            subset=[r for r in rows if r["kind"]==kind and first<=r["line"]<first+COUNT]
            payload="".join(json.dumps(r,separators=(",",":"))+"\n" for r in subset)
            (out/name).write_text(payload)
            outputs[name]=hashlib.sha256(payload.encode()).hexdigest()
    (out/"report.json").write_text(json.dumps(dict(started_at=started,completed_at=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),manifest=manifest,outputs=outputs,rows=len(rows)),separators=(",",":"))+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    main(a.data,a.out)
