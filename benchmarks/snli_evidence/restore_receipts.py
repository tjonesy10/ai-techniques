"""Restore exact X55 compressed receipt archives from repository fragments."""
import hashlib,json,gzip,base64,sys
from pathlib import Path
src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
f=json.loads((src/"frozen.json").read_text());r=json.loads((src/"report.json").read_text())
for name,expected in [("dev",f["dev_receipt_sha"]),("test",r["receipt_sha"])]:
    parts=sorted(src.glob(f"{name}.b64.part*"));assert parts
    raw=b"".join(p.read_bytes() for p in parts)
    assert hashlib.sha256(gzip.decompress(base64.b64decode(raw,validate=True))).hexdigest()==expected
    (out/f"{name}.b64").write_bytes(raw)
for name in ("frozen.json","report.json"): (out/name).write_bytes((src/name).read_bytes())
print("Two receipt archive hashes reconstructed exactly.")
