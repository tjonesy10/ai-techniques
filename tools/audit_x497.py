"""Recount outcome receipts without fitting or invoking any router."""
import collections,gzip,json,sys
from pathlib import Path
out=Path(sys.argv[1])
s=json.loads((out/'summary.json').read_text())
rows=[json.loads(line) for line in gzip.open(out/'traces.jsonl.gz','rt')]
keys=set();totals=collections.defaultdict(collections.Counter)
families={tuple(x[:2]) for x in s["source_rows"]}
assert len(families)==256 and len(rows)==4*3584
for arm,k,i,rev,variant,route,truth,released,correct,asked in rows:
    key=(arm,k,i,rev,variant)
    assert key not in keys and (k,i) in families;keys.add(key)
    expected=k if variant in {"canonical","paraphrase1","paraphrase2"} and (rev==1 or k in {"bool","math"}) else "hold"
    assert truth==expected
    assert not correct or (released and expected!="hold" and route==expected)
    assert not asked or (arm=="confirmation" and variant!="canonical")
    count=totals[arm]
    count["requests"]+=1;count["eligible"]+=truth!="hold";count["correct"]+=correct
    count["wrong"]+=released and not correct;count["held"]+=not released
    count["missed"]+=truth!="hold" and not correct;count["confirmations"]+=asked
assert dict(totals)=={k:x["counts"] for k,x in s["stats"].items()}
print(json.dumps({"receipt_rows":len(rows),"distinct_operands":len(families),"recount":dict(totals)},indent=2))
