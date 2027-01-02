"""Independent exact recount from the frozen X655 choices and X663 raw logits."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"runs/X655-dev-001"
def audit(out):
    manifest={r["id"]:r for r in json.loads((SOURCE/"manifest.json").read_text())}
    expected={r["id"]:r["target"] for r in json.loads((SOURCE/"contracts.json").read_text())}
    p=json.loads((out/"process.json").read_text())
    assert hashlib.sha256((out/"raw.tsv").read_bytes()).hexdigest()==p["raw_sha256"]
    assert hashlib.sha256((SOURCE/"inputs.tsv").read_bytes()).hexdigest()==p["input_sha256"]
    actual={};wrong=equal=0
    for line in (out/"raw.tsv").read_text().splitlines():
        fields=line.split("\t")
        if fields[0]=="LOAD":continue
        pid=fields[0];assert pid not in actual and pid in manifest and len(fields)==12
        m=manifest[pid];values=list(map(float,fields[6:10]))
        assert fields[3] in "ABCD" and values[ord(fields[3])-65]==max(values)
        selected=m["options"][ord(fields[3])-65]
        target=expected[m["task"]]
        actual[pid]=selected==target
        wrong+=selected!="HOLD" and selected!=target
        equal+=target!="HOLD" and selected not in ("HOLD",target)
    both=sum(all(actual.get(f"{i}-{v}",False) for v in (0,1)) for i in expected)
    counts=dict(actual_forwards=len(actual),both_correct=both,correct=sum(actual.values()),wrong_nonhold=wrong,equal_wrong=equal)
    result=json.loads((out/"score.json").read_text())
    assert all(result[k]==v for k,v in counts.items())
    assert result["qualification"]==(p["exit_code"]==0 and len(actual)==24 and both>=9 and wrong==0)
    return dict(**counts,match=True)
if __name__=="__main__":
    out=Path(sys.argv[1]);r=audit(out);(out/"audit.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n");print(r)
