"""Restore archived receipts without redistributing raw dataset grids."""
import base64,gzip,hashlib,json,sys
from pathlib import Path
root=Path(__file__).parent
raw=gzip.decompress(base64.b64decode(''.join(p.read_text().strip() for p in sorted(root.glob('receipts-*.b64')))))
report=json.loads((root/'report.json').read_text())
assert hashlib.sha256(raw).hexdigest()==report['receipt_archive_sha256']
rows=json.loads(raw);inputs=json.loads(Path(sys.argv[1]).read_text())
assert len(rows)==len(inputs)==120
for row,t in zip(rows,inputs):
    assert row['id']==t['id']
    row['policies']['copy']['prediction']=t['test']
print(json.dumps(rows,separators=(',',':')))
