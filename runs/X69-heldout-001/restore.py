import base64,gzip,json,sys,hashlib
from pathlib import Path
root=Path(__file__).parent
packed=json.loads(gzip.decompress(base64.b64decode(''.join(p.read_text() for p in sorted(root.glob('raw.part*.gz.b64'))))))
for rec in packed['records']:
    for trial in rec['trials']:
        for row in trial['rows']:
            row['path']=packed['paths'][row['path']]
raw=json.dumps(packed['records'],separators=(',',':')).encode()+b'\n'
assert hashlib.sha256(raw).hexdigest()=='e201a5e4c0907ece460bf08294124ebbd8d52d42fe47cbc638190acdcff9f91c'
sys.stdout.buffer.write(raw)
