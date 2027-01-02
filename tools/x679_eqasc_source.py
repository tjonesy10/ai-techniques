"""Metadata/identity-only parser. Never reads turk_label.label."""
from collections import Counter
from pathlib import Path
import sys
from tools import x677_qasc_bridge as b, x673_qasc_receipt as w
from tools.x671_qasc_source import QASC,norm,open_pinned
SIZE=43165604
SCORE_PIN="a15725cfe148f4a843fa2081f587649757c536d4d1355b475e370fa597fc9c4b"

def receive(first,second):
    if first.stat().st_size != SIZE or second.stat().st_size != SIZE:raise ValueError("source size")
    raw=first.read_bytes()
    if w.sha(raw)!=w.sha(second.read_bytes()):raise ValueError("download mismatch")
    return raw

def roster(data,expected):
    if type(data)!=list or len(data)!=len(expected):raise ValueError("row count")
    ids=[r["id"] for r in data]
    if any(type(i)!=str for i in ids) or len(set(ids))!=len(ids) or set(ids)!=expected:raise ValueError("ID roster")
    return {r["id"]:r for r in data}

def compare(r,c,target):
    q=r["question"]; opts=q["choices"]
    if type(opts)!=list or len(opts)!=8 or {o["label"] for o in opts}!=set("ABCDEFGH"):raise ValueError("choice shape")
    if r["answerKey"] not in "ABCDEFGH" or len(r["answerKey"])!=1:raise ValueError("answer key")
    answer=next(o for o in opts if o["label"]==r["answerKey"])
    pairs=[r["fact1"],r["fact2"]]; facts=c[1:3]
    result=dict(question_exact=q["stem"]==c[0],options_exact=sorted(o["text"] for o in opts)==sorted(c[3]),answer_exact=answer["text"]==target,facts_exact=sorted(pairs)==sorted(facts),
                question_norm=norm(q["stem"])==norm(c[0]),options_norm=sorted(norm(o["text"]) for o in opts)==sorted(map(norm,c[3])),answer_norm=norm(answer["text"])==norm(target),facts_norm=sorted(map(norm,pairs))==sorted(map(norm,facts)))
    result["identity_exact"]=all(result[k] for k in ("question_exact","options_exact","answer_exact","facts_exact"))
    result["identity_norm"]=all(result[k] for k in ("question_norm","options_norm","answer_norm","facts_norm"))
    result.update(retrieved_exact=0,retrieved_norm=0,exact_with_turk_metadata=0)
    if type(answer["chains"])!=list:raise ValueError("chains")
    for chain in answer["chains"]:
        if type(chain)!=list or len(chain)!=3:raise ValueError("chain shape")
        texts=[chain[0]["text"],chain[1]["text"]]
        if sorted(texts)==sorted(facts):
            result["retrieved_exact"]+=1
            if chain[2].get("turk_label") is not None:result["exact_with_turk_metadata"]+=1
        if sorted(map(norm,texts))==sorted(map(norm,facts)):result["retrieved_norm"]+=1
    return result

def main(qroot,sroot,manifest,score,first,second,out):
    raw=receive(first,second)
    data=w.strict_json(raw)
    p=open_pinned(qroot,"validation",QASC["validation"])
    expected=set(p.read(columns=["id"]).column("id").to_pylist())
    byid=roster(data,expected)
    rows=b.inputs(qroot,sroot,manifest)
    if w.sha(score.read_bytes())!=SCORE_PIN:raise ValueError("score pin")
    scores=w.strict_json(score.read_bytes())["records"]
    if len(scores)!=12 or {r["id"] for r in scores}!=set(rows):raise ValueError("score roster")
    result=[]
    for s in scores:
        i=s["id"];c=rows[i][1]
        if type(s["target"])!=int or not 0<=s["target"]<8:raise ValueError("target")
        result.append(dict(id=i,**compare(byid[i],c,c[3][s["target"]])))
    counts={k:sum(r[k] for r in result) for k in result[0] if k!="id"}
    out.write_bytes(w.render(dict(source_sha256=w.sha(raw),source_bytes=len(raw),unique_ids=len(byid),qualification_rows=len(result),counts=counts,rows=result,annotation_values_read=0,reserve_rows_inspected=0,model_forwards=0,gate=True)))

if __name__=="__main__":main(*map(Path,sys.argv[1:]))
