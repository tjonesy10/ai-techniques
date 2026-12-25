"""Recount trace and step results from persisted rows and pre-registered gold."""
import json,sys
from pathlib import Path
from fixtures import cases
def verify(path):
    report=json.loads((path/"report.json").read_text())
    rows=[json.loads(line) for name in report["case_files"] for line in (path/name).read_text().splitlines()]
    fs={c["id"]:c["gold"] for c in cases()}
    assert len(rows)==len(fs)==len({r["id"] for r in rows})
    for r in rows:
        assert r["gold"]["verdicts"]==fs[r["id"]]
        assert r["gold"]==r["trace_gate"]
        assert r["gold"]["first_error"]==next((i for i,v in enumerate(fs[r["id"]]) if v!="accepted"),None)
    m=report["metrics"]
    assert m["traces"]==len(rows) and m["steps"]==sum(map(len,fs.values()))
    assert m["invalid_gold_steps"]==sum(v!="accepted" for vs in fs.values() for v in vs)
    assert m["final_answer_only_accepts"]==sum(r["gold"]["final_status"]=="supported" for r in rows)
    assert m["final_answer_only_false_trace_accepts"]==sum(r["gold"]["final_status"]=="supported" and r["gold"]["first_error"] is not None for r in rows)
    for mode in ("trace_gate","global_only"):
        assert m[mode]["exact_verdict_traces"]==sum(r[mode]["verdicts"]==fs[r["id"]] for r in rows)
        assert m[mode]["exact_first_error"]==sum(r[mode]["first_error"]==r["gold"]["first_error"] for r in rows)
        assert m[mode]["exact_steps"]==sum(a==b for r in rows for a,b in zip(r[mode]["verdicts"],fs[r["id"]]))
        assert m[mode]["false_admissions"]==sum(a=="accepted" and b!="accepted" for r in rows for a,b in zip(r[mode]["verdicts"],fs[r["id"]]))
    assert all(report["controls"].values())
    return m
if __name__=="__main__":print(json.dumps(verify(Path(sys.argv[1]))))
