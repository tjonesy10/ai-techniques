"""Strict JSON source admission, intentionally rejects duplicate members."""
import hashlib, json, sys
from pathlib import Path
PINS={'tests.json':('ae1f7f02b66f3f924b21efcd3ce42b28296a024e',18707),'spec_tests.json':('c160535b340f7c21388a463616ef0bfb4db5f9ca',4031)}
def pairs(items):
    result={}
    for k,v in items:
        if k in result:raise ValueError('duplicate key '+k)
        result[k]=v
    return result
def inspect(root):
    results={}
    for f,(sha,n) in PINS.items():
        raw=(root/f).read_bytes()
        assert len(raw)==n and hashlib.sha1(f'blob {n}\0'.encode()+raw).hexdigest()==sha
        try:json.loads(raw,object_pairs_hook=pairs);status='admitted'
        except ValueError as e:status=str(e)
        results[f]=dict(sha256=hashlib.sha256(raw).hexdigest(),bytes=n,status=status)
    return results
if __name__=='__main__':print(json.dumps(inspect(Path(sys.argv[1])),indent=2))
