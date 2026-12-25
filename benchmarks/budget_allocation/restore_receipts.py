"""Reconstruct exact X54 audit archives from repository fragments."""
import base64,gzip,hashlib,json,sys
from pathlib import Path
src=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
report=json.loads((src/"report.json").read_text());table=json.loads((src/"allocator.json").read_text())
for name in ("dev","clean","typo"):
    parts=sorted(src.glob(f"{name}.b64.part*"));assert parts
    raw_b64=b"".join(p.read_bytes() for p in parts)
    raw=gzip.decompress(base64.b64decode(raw_b64,validate=True))
    expected=table["dev_sha"] if name=="dev" else report["mix"][name]["receipt_sha"]
    assert hashlib.sha256(raw).hexdigest()==expected
    (dest/f"{name}.jsonl.gz.b64").write_bytes(raw_b64)
for name in ("allocator.json","report.json","frozen.json"):
    (dest/name).write_bytes((src/name).read_bytes())
print("All three frozen receipt archives restored and hash checked.")
