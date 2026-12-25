"""Metadata-only stratified manifest: no teacher solution or verifier flag read."""
import hashlib,json,sys
from collections import defaultdict
import pyarrow.parquet as pq
SHA="e1fc054c69ebbd75961202e16813c9392b533954eefb47d4ab82b743f8cb35cb"
SALT="ai-techniques-X74-audit-v1"
path=sys.argv[1]
with open(path,"rb") as f: actual=hashlib.file_digest(f,"sha256").hexdigest()
assert SHA==actual
groups=defaultdict(list)
for i,r in enumerate(pq.read_table(path,columns=["id","domain","source","difficulty"]).to_pylist()):
    if r["domain"]=="ml_math":
        key=hashlib.sha256((SALT+"|"+r["id"]).encode()).hexdigest()
        groups[r["source"]].append({"index":i,"id":r["id"],"difficulty":r["difficulty"],"rank_hash":key})
out={"dataset_revision":"a130bc6298412a468154910823a5adf918837b6a","sha256":SHA,"salt":SALT,"domain":"ml_math","groups":[{"source":k,"population":len(v),"sample":sorted(v,key=lambda r:(r["rank_hash"],r["id"]))[:2]} for k,v in sorted(groups.items())]}
print(json.dumps(out,indent=2))
