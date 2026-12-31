import hashlib
import json
import sys
from pathlib import Path
from tools.audit_x561 import audit

if __name__=="__main__":
    root,a,b,dest=map(Path,sys.argv[1:])
    result=audit(root,[a,b])
    pins=json.loads(Path("docs/cldr-blob-pins.json").read_text())
    pin_ok=all(hashlib.sha1(f"blob {size}\0".encode()+
                (root/f"{v}-{role}.json").read_bytes()).hexdigest()==blob
                and (root/f"{v}-{role}.json").stat().st_size==size
                for v,role,blob,size,url in pins)
    for r,path in zip(result["replays"],[a,b]):
        controls=json.loads(path.with_suffix(".controls.json").read_text())
        r["rehash_controls"]=len(controls)
        r["gates"][4] &= pin_ok and len(controls)==40 and len({tuple(c[:3]) for c in controls})==40 and all(c[3] for c in controls)
    result["blob_pins_verified"]=pin_ok
    dest.write_text(json.dumps(result,indent=2))
    print(json.dumps(result))
    if not all(all(r["gates"]) for r in result["replays"]):
        sys.exit(1)
