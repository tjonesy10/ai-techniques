import copy, json, sys
from pathlib import Path

def expected(path):
    rows = [json.loads(line) for line in Path(path).read_text().splitlines()]
    out = {}
    for row in rows:
        if row["policy"] != "fenced": continue
        for e in row["events"]:
            s = e["snapshot"]
            key = tuple(map(str, (row["state"],row["grant"],row["assigned"],row["order"],e["op"])))
            assert key not in out
            out[key] = (e["result"],str(s["grant"]),str(s["generation"]),";".join(",".join(map(str,x)) for x in s["effects"]))
    assert len(out)==216
    return out

def observed(lines):
    out = {}
    for line in lines:
        parts=line.split("|")
        assert len(parts)==9
        key=tuple(parts[:5])
        assert key not in out
        out[key]=tuple(parts[5:])
    return out

def match(lines, target):
    try: return observed(lines)==target
    except AssertionError: return False

def main():
    target=expected(sys.argv[1])
    lines=Path(sys.argv[2]).read_text().splitlines()
    good=match(lines,target)
    corruptions=[lines[:-1],lines+[lines[0]], [lines[0]+"bad"]+lines[1:]]
    rejected=sum(not match(c,target) for c in corruptions)
    proof_log=Path(sys.argv[3]).read_text()
    names=["preserves","run_valid","receipt_settles","denied_unchanged","fenced_predecessor","assignment_preserves","commit_requires_grant","denies_not_closed"]
    proofs=all("Provider."+n in proof_log for n in names) and "sorryAx" not in proof_log and "error:" not in proof_log
    gates={"proofs":proofs,"all_historical_events":good,"corruptions":rejected==3}
    print(json.dumps({"cases":len(target)//3,"events":len(target),"theorems":len(names),"corruptions_rejected":rejected,"gates":gates},indent=2))
    assert all(gates.values())
if __name__=="__main__":main()
