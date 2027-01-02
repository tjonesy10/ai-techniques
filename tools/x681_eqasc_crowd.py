"""Audit only the aggregate crowd-label field for exact admitted gold chains."""
from collections import Counter
from pathlib import Path
import sys
from tools import x680_eqasc_numeric as n
old = n.old
PIN = "4e02292baf1f0803ae96d4bbafa7214c9510cf0e6e74e3471f2a1e6bba4d4cd2"
EXPECTED = {"3QFUFYSY9YEMO23L6P9I9FFEY08F4H":1,"39LOEL67OS4SRRAUYXYTPI6MKJR83X":1,"35DR22AR5DJI6SB265AL5HNFAOCX3X":2}
KNOWN = {"yes","no","fact1","fact2","?","fact12","not-quite","unsure","bad-answer"}

def label(meta):
    if type(meta) is not dict or "label" not in meta:
        raise ValueError("unrecognized annotation schema")
    v = meta["label"]
    if v is None: return v, "missing"
    if type(v) is not str or v not in KNOWN:
        raise ValueError("unknown label")
    return v, {"yes":"support","no":"reject"}.get(v,"hold")

def matched(r,c,target,count):
    check=old.compare(r,c,target)
    if not check["identity_exact"] or check["retrieved_exact"]!=count or check["exact_with_turk_metadata"]!=count:
        raise ValueError("identity/count mismatch")
    answer=next(o for o in r["question"]["choices"] if o["label"]==r["answerKey"])
    facts=c[1:3]
    out=[]
    for j,chain in enumerate(answer["chains"]):
        texts=[chain[0]["text"],chain[1]["text"]]
        if sorted(texts)!=sorted(facts): continue
        v, cls=label(chain[2]["turk_label"])
        out.append(dict(chain_index=j, fact_order="forward" if texts==facts else "reverse",
                        raw_aggregate_label=v,classification=cls,author_gold_default="support"))
    return out

def group(records):
    classes={r["classification"] for r in records}
    return next(iter(classes)) if len(classes)==1 and classes <= {"support","reject"} else "hold"

def main(qroot,sroot,manifest,score,audit,first,second,out):
    if old.w.sha(audit.read_bytes())!=PIN: raise ValueError("audit pin")
    a=old.w.strict_json(audit.read_bytes())
    if {r["id"]:r["retrieved_exact"] for r in a["rows"] if r["retrieved_exact"]}!=EXPECTED:
        raise ValueError("audit roster")
    raw=old.receive(first,second)
    if old.w.sha(raw)!=n.PIN: raise ValueError("source pin")
    p=old.open_pinned(qroot,"validation",old.QASC["validation"])
    byid=old.roster(old.w.strict_json(raw),set(p.read(columns=["id"]).column("id").to_pylist()))
    rows=old.b.inputs(qroot,sroot,manifest)
    if old.w.sha(score.read_bytes())!=old.SCORE_PIN: raise ValueError("score pin")
    scores=old.w.strict_json(score.read_bytes())["records"]
    if len(scores)!=12 or {s["id"] for s in scores}!=set(rows): raise ValueError("score roster")
    result=[]
    for s in scores:
        i=s["id"]
        if i not in EXPECTED: continue
        c=rows[i][1]
        if type(s["target"]) is not int or not 0<=s["target"]<8: raise ValueError("target")
        records=matched(n.adapt(byid[i]),c,c[3][s["target"]],EXPECTED[i])
        result.append(dict(id=i,prior_bridge=s["status"],raw_records=records,question_class=group(records)))
    if len(result)!=3 or sum(len(r["raw_records"]) for r in result)!=4: raise ValueError("coverage")
    out.write_bytes(old.w.render(dict(gate=True,records=result,questions=dict(Counter(r["question_class"] for r in result)),
        raw_record_counts=dict(Counter(x["classification"] for r in result for x in r["raw_records"])),
        unassessed_questions=9,aggregate_fields_read=4,individual_votes_read=0,reserve_content_inspected=0,model_forwards=0)))
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
