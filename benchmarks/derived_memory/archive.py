"""Lossless compact archive for the generated report."""
import base64,gzip,json,sys
from pathlib import Path
from derived_memory import canonical
KEYS=("view","revision","computed","hit","answer","scans","checks")
def pack(report):
    hashes=sorted({r["answer"] for c in report["cases"] for r in c["rows"]})
    idx={h:i for i,h in enumerate(hashes)}
    cases=[]
    for c in report["cases"]:
        rows=[[idx[r[k]] if k=="answer" else r[k] for k in KEYS] for r in c["rows"]]
        cases.append({**c,"rows":rows})
    return {"keys":KEYS,"hashes":hashes,"cases":cases}
def unpack(p):
    assert p["keys"]==list(KEYS)
    return {"cases":[{**c,"rows":[{k:p["hashes"][v] if k=="answer" else v for k,v in zip(KEYS,row)} for row in c["rows"]]} for c in p["cases"]]}
def main():
    if sys.argv[1]=="pack":
        raw=Path("report.json").read_bytes()
        compact=canonical(pack(json.loads(raw))).encode()
        encoded=base64.b64encode(gzip.compress(compact,mtime=0)).decode()
        assert canonical(unpack(json.loads(compact))).encode()==raw
        for p in Path(".").glob("report.part*.gz.b64"):p.unlink()
        for i in range(0,len(encoded),32000):Path(f"report.part{i//32000:02d}.gz.b64").write_text(encoded[i:i+32000]+"\n")
        print(len(encoded))
    else:
        compact=gzip.decompress(base64.b64decode("".join(p.read_text().strip() for p in sorted(Path(".").glob("report.part*.gz.b64")))))
        Path("report.json").write_text(canonical(unpack(json.loads(compact))))
if __name__=="__main__":main()
