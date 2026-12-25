"""Independent history-based verifier (no import of candidate policy)."""
import base64, gzip, hashlib, json, sys, copy
from pathlib import Path
from collections import defaultdict

def decode(path):
    data=Path(path).read_bytes()
    return gzip.decompress(base64.b64decode(data)) if str(path).endswith(".b64") else data

def inputs(path, expected):
    raw=decode(path)
    assert hashlib.sha256(raw).hexdigest()==expected
    return {r["id"]:r["correct"] for line in raw.splitlines() if (r:=json.loads(line))["arm"]=="full_word" and r["accepted"]}

def verify(rows, sources):
    i=0
    for seed in range(520,525):
      for alias in (False,True):
       for policy in ("frozen","periodic","global","scoped","full"):
        past=defaultdict(list)
        for phase in ("source","target","return"):
         source=sources[phase=="target"]
         key="target" if policy=="scoped" and not alias and phase=="target" else "source"
         ids=sorted(source,key=lambda ident:hashlib.sha256(("%s:%s:%s"%(seed,phase,ident)).encode()).hexdigest())
         for ident in ids:
          hist=past[key]
          reviews=[x for x in hist if x[0]=="review"]
          # Recompute trust from audit history alone, starting with source trust.
          trusted=(key=="source")
          if policy in ("global","scoped"):
           for j in range(len(reviews)):
            window=[x[1] for x in reviews[max(0,j-7):j+1]]
            if sum(not v for v in window)>=2: trusted=False
            elif len(window)==8: trusted=True
          audit=policy=="full" or (policy!="frozen" and (len(hist)+1)%5==0)
          decision="review" if audit else "unchecked" if trusted or policy in ("frozen","periodic") else "hold"
          gold=source[ident]
          observed=gold if audit else None
          end=trusted
          if audit and policy in ("global","scoped"):
           window=([x[1] for x in reviews]+[gold])[-8:]
           if window.count(False)>=2: end=False
           elif len(window)==8: end=True
          assert rows[i]==[seed,alias,policy,phase,ident,decision,observed,trusted,end,gold], (i, rows[i])
          hist.append((decision,observed))
          i+=1
    assert i==len(rows)

def main():
    src=inputs(sys.argv[1],"90d078e867d3040455edcd29a1633663d59bdbc7fc00f7bebceaff18e44ebbce")
    tgt=inputs(sys.argv[2],"811793f4a5b0b01af0c4033adb5cd0a9c251408b321bb3bf120a53ef8d564d8a")
    raw=decode(sys.argv[3]); rows=[json.loads(line) for line in raw.splitlines()]
    verify(rows,(src,tgt))
    # Corrupt individual fields and ensure the independent replay rejects each.
    controls=[(0,4,"not-a-source-id"),(0,5,"review"),(0,9,not rows[0][9])]
    i=next(i for i,r in enumerate(rows) if r[5]=="hold")
    controls.extend([(i,5,"unchecked"),(i,7,True),(i,6,True)])
    rejected=0
    for idx,col,val in controls:
        changed=copy.deepcopy(rows);changed[idx][col]=val
        try: verify(changed,(src,tgt))
        except AssertionError: rejected+=1
        else: raise AssertionError("corruption accepted")
    print(json.dumps({"verified":len(rows),"corruptions_rejected":rejected,"sha256":hashlib.sha256(raw).hexdigest()}))
if __name__=="__main__":
    main()
