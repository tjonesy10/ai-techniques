"""Retrospective error analysis of recorded X451 cases, not a held-out eval."""
import argparse
import csv
import hashlib
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

from runtime import schema_reports as generic
from tools.x451_squall_reports import GRAMMAR, WTQ_ROOT, norm, score, overlap, verify_inputs
from tools.x450_confirmed_intent import digest

def diagnose(old, record, headers, rows):
    match = GRAMMAR.fullmatch(" ".join(x[1] for x in record["sql"]))
    assert match is not None
    _, col, literal = match.groups()
    i = int(col[1:]) - 1
    gold = norm(literal.replace("''", "'"))
    assert old["gold_column"] == i and old["gold_value"] == digest(gold)
    normalized = [[norm(v) for v in r] for r in rows]
    assert sum(r[i] == gold for r in normalized) == old["target"]
    cardinality = len({r[i] for r in normalized})
    gold_binary = cardinality == 2 and all(r[i] for r in normalized)
    if old["supported"]:
        cause = "corrected_shortlist_miss" if old["correction"] else "supported_top1"
    elif not gold_binary:
        cause = "gold_column_not_binary"
    else:
        assert not old.get("projection_missing")
        cause = "wrong_binary_column"
    s = dict(table=old["table"], columns=[[f"c{j+1}", "text"] for j in range(len(headers))])
    plan = dict(filter=col, value=gold, agg="count", measure=None)
    # Existing annotation is a diagnostic oracle only. No SQL, approval or settlement.
    representable = generic.schema_ok(s) and generic.rows_ok(s, normalized) and generic.plan_ok(s, plan)
    question = " ".join(record["nl"])
    # Match exactly the old lexical signal, without binary pruning: assess ambiguity, not a new model.
    values = [(j,v) for j in range(len(headers)) for v in sorted({r[j] for r in normalized}) if v]
    gold_key = (score(question,gold), overlap(question,headers[i]))
    keys = [(score(question,v),overlap(question,headers[j])) for j,v in values]
    better = sum(k>gold_key for k in keys)
    equal = sum(k==gold_key for k in keys)
    return dict(id=old["id"],table=old["table"],cause=cause,gold_cardinality=cardinality,
                generic_representable=representable,mention=bool(gold_key[0][0]),
                lexical_strictly_better=better,lexical_tied=equal)

def audit(squall,wtq,receipts):
    verify_inputs(squall,wtq)
    records={r["nt"]:r for r in json.loads(squall.read_text())}
    traces=json.loads(receipts.read_text())
    assert len({t["id"] for t in traces})==len(traces)
    out=[]
    with zipfile.ZipFile(wtq) as z:
        for t in traces:
            r=records[t["id"]]
            assert t["table"]==r["tbl"]
            a,b=r["tbl"].split("_")
            raw=z.read(f"{WTQ_ROOT}/csv/{a}-csv/{b}.csv")
            assert hashlib.sha256(raw).hexdigest()==t["table_sha"]
            headers,*rows=list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
            out.append(diagnose(t,r,headers,rows))
    groups={}
    for name,n in sorted(Counter(x["cause"] for x in out).items()):
        subset=[x for x in out if x["cause"]==name]
        groups[name]=dict(n=n,representable=sum(x["generic_representable"] for x in subset),
            explicit_value_mention=sum(x["mention"] for x in subset),
            lexical_unique_best=sum(x["lexical_strictly_better"]==0 and x["lexical_tied"]==1 for x in subset),
            lexical_best_tied=sum(x["lexical_strictly_better"]==0 and x["lexical_tied"]>1 for x in subset),
            lexical_lower=sum(x["lexical_strictly_better"]>0 for x in subset))
    return dict(total=len(out),groups=groups,receipt_sha=hashlib.sha256(receipts.read_bytes()).hexdigest(),
        case_digest=digest(out),cases=out)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("squall",type=Path);p.add_argument("wtq",type=Path)
    p.add_argument("receipts",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();result=audit(a.squall,a.wtq,a.receipts)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="cases"},indent=2,sort_keys=True))
