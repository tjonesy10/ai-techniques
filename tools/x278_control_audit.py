"""Post-run extra controls for X278, without changing frozen scoring."""
import argparse, copy, hashlib, json
from pathlib import Path
import pyarrow.parquet as pq
from benchmarks.wikisql import model as m
from tools.x278_wikisql_audit import derive_candidates, reconstruct_prompt, sql_hash
import random

def main(source,out):
    man=json.loads((out/"manifest.json").read_text())
    rec={r["idx"]:r for r in man["rows"] if r["key"].endswith("-original")}
    index=-1; samples={}
    for batch in pq.ParquetFile(source).iter_batches(batch_size=512):
        for raw in batch.to_pylist():
            index+=1
            if index in rec:samples[index]=raw
    i=next(iter(rec)); raw=samples[i];x=m.parse(raw)
    _,_,choices=derive_candidates(x);choices.append(None);random.Random(278000+i).shuffle(choices)
    def verify(row):
        return (row["choices"]==choices and
                row["prompt_sha256"]==hashlib.sha256(reconstruct_prompt(raw,x,choices).encode()).hexdigest())
    assert verify(rec[i])
    controls={}
    for slot,name in enumerate(("column","aggregate","condition")):
        altered=copy.deepcopy(rec[i])
        first=next(q for q in altered["choices"] if q is not None)
        first[slot]+=1
        controls[name]=not verify(altered)
    text_case=next(m.parse(r) for r in samples.values() if "text" in r["table"]["types"])
    controls["invalid_text_sum"]=sql_hash(text_case,[text_case["types"].index("text"),4,0]) is None
    altered=copy.deepcopy(rec[i]);altered["prompt_sha256"]=hashlib.sha256(b"wrong prompt").hexdigest()
    controls["altered_prompt"]=not verify(altered)
    assert all(controls.values())
    return controls

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    r=main(a.source,a.output); print(json.dumps(r,indent=2));(a.output/"extra-controls.json").write_text(json.dumps(r,indent=2)+"\n")
