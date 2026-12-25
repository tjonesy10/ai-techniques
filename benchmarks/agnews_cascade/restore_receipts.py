"""Rebuild and hash-check primary receipts from losslessly stored secondary rows."""
import base64,gzip,hashlib,json,sys
from pathlib import Path
src=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
primary=json.loads((src/"metrics.json").read_text())
secondary=json.loads((src/"secondary_metrics.json").read_text())
for mix in ("clean","typo"):
    contents=b"".join(p.read_bytes() for p in sorted(src.glob(f"{mix}.secondary.b64.part*")))
    raw=gzip.decompress(base64.b64decode(contents))
    assert hashlib.sha256(raw).hexdigest()==secondary["mixes"][mix]["receipt_sha"]
    (dest/f"{mix}.secondary.jsonl.gz.b64").write_bytes(contents)
    rows=[json.loads(s) for s in raw.splitlines()]
    for row in rows:
        row[5]=row[6]=False # primary froze zero threshold; all margins nonnegative.
        assert row[4]>=0
    first=b"".join((json.dumps(r,separators=(",",":"))+"\n").encode() for r in rows)
    assert hashlib.sha256(first).hexdigest()==primary["mixes"][mix]["receipt_sha"]
    (dest/f"{mix}.jsonl.gz.b64").write_bytes(base64.b64encode(gzip.compress(first,mtime=0)))
print("Both primary and secondary receipt hashes reproduced.")
