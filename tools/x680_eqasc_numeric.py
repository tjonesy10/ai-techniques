"""Replay X679 with a strict source-specific numeric-string label adapter."""
from pathlib import Path
import sys
from tools import x679_eqasc_source as old

PIN = "515a34a92c4e69d54939d4b1c3c07fd17eb319d42b7cd0daf7fcfe81f372df8b"
LABELS = dict(zip("12345678", "ABCDEFGH"))

def adapt(row):
    q = row["question"]
    opts = q["choices"]
    if type(opts) is not list or len(opts) != 8:
        raise ValueError("numeric choice shape")
    labels = [o["label"] for o in opts]
    if any(type(k) is not str or k not in LABELS for k in labels) or len(set(labels)) != 8:
        raise ValueError("numeric choice labels")
    key = row["answerKey"]
    if type(key) is not str or key not in LABELS:
        raise ValueError("numeric answer key")
    return {"question": {"stem": q["stem"], "choices": [
        {"label": LABELS[o["label"]], "text": o["text"], "chains": o["chains"]} for o in opts
    ]}, "answerKey": LABELS[key], "fact1": row["fact1"], "fact2": row["fact2"]}

def main(qroot,sroot,manifest,score,first,second,out):
    raw = old.receive(first,second)
    if old.w.sha(raw) != PIN: raise ValueError("source pin")
    data = old.w.strict_json(raw)
    p = old.open_pinned(qroot,"validation",old.QASC["validation"])
    expected = set(p.read(columns=["id"]).column("id").to_pylist())
    byid = old.roster(data,expected)
    rows = old.b.inputs(qroot,sroot,manifest)
    if old.w.sha(score.read_bytes()) != old.SCORE_PIN: raise ValueError("score pin")
    scores = old.w.strict_json(score.read_bytes())["records"]
    if len(scores) != 12 or {r["id"] for r in scores} != set(rows): raise ValueError("score roster")
    result = []
    for s in scores:
        i = s["id"]; c = rows[i][1]
        if type(s["target"]) is not int or not 0 <= s["target"] < 8: raise ValueError("target")
        result.append(dict(id=i,**old.compare(adapt(byid[i]),c,c[3][s["target"]])))
    counts = {k:sum(r[k] for r in result) for k in result[0] if k != "id"}
    out.write_bytes(old.w.render(dict(source_sha256=PIN,source_bytes=len(raw),unique_ids=len(byid),
        qualification_rows=len(result),counts=counts,rows=result,annotation_values_read=0,
        reserve_rows_inspected=0,model_forwards=0,gate=True)))

if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
