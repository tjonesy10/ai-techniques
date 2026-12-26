"""Independent task answer key and strict receipt acceptance."""
import argparse
import json
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
# Independently worked answers; choices refer to the frozen question fixture.
KEY={"a1":"B","a2":"C","a3":"A","a4":"D","s1":"C","s2":"A","s3":"D","s4":"B",
     "l1":"D","l2":"C","l3":"A","l4":"B"}
def raw_label(hexbytes):
    try:
        val=bytes.fromhex(hexbytes).decode().strip()
    except (UnicodeError,ValueError):
        return None
    return val if val in {"A","B","C","D"} else None

def audit(path):
    output={}
    for name in ("dory1","dory4","inkling3"):
        receipt=json.loads((path/(name+".receipt.json")).read_text())
        lines=(path/(name+".tsv")).read_text().splitlines()
        seen=set(); arms={x:Counter() for x in ("direct","example")}
        rows=[]
        for line in lines:
            if line.startswith("LOAD\t"):
                continue
            key,n,h,guess,cpu,wall=line.split("\t")
            task,arm=key.split("-")
            assert task in KEY and arm in arms and key not in seen
            assert int(n)>0 and float(cpu)>=0 and float(wall)>=0 and guess in "ABCD" and len(guess)==1
            seen.add(key); raw=raw_label(h); gold=KEY[task]
            arms[arm].update({"attempts":1,"raw_correct":int(raw==gold),"raw_invalid":int(raw is None),
                "constrained_correct":int(guess==gold),"prompt_tokens":int(n),
                "cpu_s":float(cpu),"wall_s":float(wall)})
            rows.append({"id":key,"gold":gold,"raw":raw,"constrained":guess})
        missing=sorted({k+"-"+a for k in KEY for a in arms}-seen)
        output[name]={"receipt":receipt,"arms":arms,"missing":missing,"rows":rows}
    return output

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("path",type=Path);a=p.parse_args()
    assert raw_label("2041")=="A" and raw_label("42")=="B"
    assert raw_label("4142") is None and raw_label("ff") is None and raw_label("0a") is None
    print(json.dumps(audit(a.path),indent=2))
