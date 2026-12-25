"""Restore auditable candidate receipts from compact archive and pinned input file."""
import base64,gzip,hashlib,json,sys
from pathlib import Path
root=Path(__file__).parent
raw=gzip.decompress(base64.b64decode((root/"receipts.b64").read_text()))
assert hashlib.sha256(raw).hexdigest()==json.loads((root/"metrics.json").read_text())["receipt_archive_sha256"]
rows=json.loads(raw);inputs=json.loads(Path(sys.argv[1]).read_text())
assert len(rows)==len(inputs)==120
for r,t in zip(rows,inputs):
    assert r["id"]==t["id"]
    r["policies"]["copy"]["prediction"]=t["test"]
print(json.dumps(rows,separators=(",",":")))
