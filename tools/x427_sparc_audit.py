"""Independent publisher-label and SQLite outcome audit, not a production authority gate."""
import argparse
from collections import Counter
import hashlib
import json
import re
import sqlite3
import time
from pathlib import Path

def canonical(sql):
    if sql is None:return None
    # Fold unquoted terms only, preserve quoted SQL literals.
    parts=re.findall(r"""'[^']*'|"[^"]*"|[A-Za-z_0-9]+|[^\s;]""",sql)
    return tuple(p if p.startswith(("'",'"')) else p.lower() for p in parts)
def execute(db,sql):
    if sql is None:return None
    t=time.perf_counter()
    try:
        with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as c:
            c.execute("PRAGMA query_only=ON")
            allowed={sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ,sqlite3.SQLITE_FUNCTION}
            c.set_authorizer(lambda action,a,b,d,src:sqlite3.SQLITE_OK if action in allowed and (action!=sqlite3.SQLITE_FUNCTION or (b or "").lower() in {"count","max","min","avg","sum","lower","upper","length","round","abs","coalesce","substr"}) else sqlite3.SQLITE_DENY)
            c.set_progress_handler(lambda:int(time.perf_counter()-t>2),1000)
            rs=c.execute(sql).fetchmany(2001)
            if len(rs)>2000:return {"error":"row_limit"}
            # Equality of row multiset; order-sensitive questions are not solved by this test.
            return {"digest":hashlib.sha256(json.dumps(sorted(map(repr,rs)),separators=(",",":")).encode()).hexdigest(),"rows":len(rs)}
    except sqlite3.Error as e:return {"error":type(e).__name__}
def main(root,out,backend):
    started=time.process_time()
    source=json.loads((root/"dev.json").read_text())
    assert hashlib.sha256((root/"dev.json").read_bytes()).hexdigest()=="cef2fd558edb6a3824fe4528496a1966fd76a75c05a1d277f50ef6781aab07d8"
    m=json.loads((out/"manifest.json").read_text())
    labels={};baseline=Counter();reference={}
    prompts=dict(line.split("\t",1) for line in (out/"inputs.tsv").read_text().splitlines())
    for obj in m["rows"]:
        k=obj["key"];i=obj["index"];row=source[i];opts=obj["choices"];gold=row["interaction_query"][-1]
        assert obj["db"]==row["db_id"] and obj["prior"]==" ".join(row["interaction_query"][-2].split())
        assert len(opts)==4 and opts.count(None)==1 and len({canonical(q) for q in opts})==4
        assert hashlib.sha256(prompts[k].encode()).hexdigest()==obj["prompt_sha256"]
        matches=[j for j,q in enumerate(opts) if q is not None and canonical(q)==canonical(gold)]
        expect=matches[0] if matches else opts.index(None)
        labels[k]=(obj,expect)
        if i in reference:continue
        db=(root/"spider_data/database"/row["db_id"]/(row["db_id"]+".sqlite")).resolve()
        g=execute(db,gold);cand=[execute(db,q) for q in opts]
        reference[i]=dict(gold=g,candidates=cand)
        exact=bool(matches)
        lexical_idx=opts.index(obj["lexical"])
        baseline["cases"]+=1;baseline["candidate_exact_coverage"]+=exact;baseline["lexical_exact"]+=lexical_idx==expect;baseline["none_exact"]+=not exact
        baseline["gold_executable"]+=bool(g and "digest" in g)
        baseline["lexical_execution_match"]+=bool(g and "digest" in g and cand[lexical_idx]==g)
        baseline["candidate_execution_coverage"]+=bool(g and "digest" in g and g in cand)
    assert len(reference)==24 and len(labels)==48
    scores={a:Counter() for a in ("full","contract")};rows=[];seen=set()
    for line in (out/(backend+".tsv")).read_text().splitlines():
        if line.startswith("LOAD\t"):continue
        key,n,raw,choice,cpu,wall=line.split("\t")
        assert key in labels and key not in seen and choice in "ABCD" and len(choice)==1
        seen.add(key)
        obj,exp=labels[key];idx="ABCD".index(choice);a=key.split("-")[1];s=scores[a]
        ref=reference[obj["index"]];g=ref["gold"];result=ref["candidates"][idx]
        exact=idx==exp;useful=exact and obj["choices"][idx] is not None
        equal=bool(g and "digest" in g and result==g)
        raw_label=bytes.fromhex(raw).decode(errors="replace").strip()
        s["count"]+=1;s["exact"]+=exact;s["exact_sql"]+=useful;s["correct_none"]+=exact and not useful
        s["wrong_sql"]+=not exact and obj["choices"][idx] is not None;s["wrong_none"]+=not exact and obj["choices"][idx] is None
        s["execution_match"]+=equal;s["raw_exact"]+=raw_label=="ABCD"[exp];s["raw_invalid"]+=raw_label not in tuple("ABCD")
        s["cpu_s"]+=float(cpu);s["tokens"]+=int(n)
        rows.append(dict(key=key,choice=choice,expected="ABCD"[exp],correct=exact,exact_sql=useful,execution_match=equal,raw=raw_label))
    assert seen==set(labels)
    result=dict(backend=backend,baseline=dict(baseline),arms={k:dict(v) for k,v in scores.items()},rows=rows,reference=reference,audit_cpu_s=time.process_time()-started,receipt=json.loads((out/(backend+".receipt.json")).read_text()))
    (out/(backend+".audit.json")).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("rows","reference")}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("out",type=Path);p.add_argument("backend");a=p.parse_args();main(a.root,a.out,a.backend)
