"""Independent coverage and outcome recount, not an independent execution."""
import json,sys
from pathlib import Path

def verify(path):
    r=json.loads(Path(path).read_text())
    rows=r["crash_cases"]
    expected={(i,m,b) for i in range(6) for m in ("atomic","split")
              for b in ("before_write","after_write","after_commit")}
    assert len(rows)==36 and {(x["fixture"],x["mode"],x["boundary"]) for x in rows}==expected
    for x in rows:
        assert x["exit_code"]==73 and x["exact_model"]
        lost=x["mode"]=="split" and x["boundary"]=="after_write"
        assert x["receipt"]== (not lost)
        expected_status="rejected:inactive or stale revision" if lost else ("retry" if x["boundary"]=="after_commit" else "applied")
        assert x["retry"]==expected_status
    assert len(r["races"])==4 and {x["fixture"] for x in r["races"]}==set(range(4))
    for x in r["races"]:
        assert x["exact_model"] and len(x["outcomes"])==2
        assert x["same_target"]==(x["fixture"]<2)
        assert x["outcomes"].count("applied")== (1 if x["same_target"] else 2)
    assert set(r["invalid_snapshots_rejected"])=={"count","index","docs"}
    return {"crashes":36,"atomic_receipts":18,"split_receipts":12,"races":4,"invalid_snapshots":3}
if __name__=="__main__":print(json.dumps(verify(sys.argv[1])))
