"""X438 trusted local side-channel adapter, not an externally accessible API."""
import json
from collections import Counter
from runtime.verified.adapters import authenticated_receipt_fixture as auth

def no_duplicates(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError("duplicate key")
        d[k]=v
    return d

def canonical(task,revision,answer):
    return json.dumps({"task_id":task,"revision":revision,"answer":answer},
                      ensure_ascii=False,separators=(",",":")).encode()

def semantic_check(payload,conn,expected,receipt):
    if type(payload) is not bytes or len(payload)>16384 or auth.digest(payload)!=expected[3]:
        return False
    # Provider-observed bytes and exact receipt digest are both bound.
    row=conn.execute("SELECT payload FROM proposal_bytes WHERE provider=? AND effect=?",(receipt[0],receipt[4])).fetchone()
    if row is None or row[0]!=payload:return False
    obj=json.loads(payload.decode("utf-8"),object_pairs_hook=no_duplicates)
    if type(obj) is not dict or set(obj)!={"task_id","revision","answer"}:return False
    if type(obj["task_id"]) is not str or type(obj["revision"]) is not int or obj["revision"]<=0:return False
    answer=obj["answer"]
    if type(answer) is not str or len(answer.encode("utf-8"))>8192:return False
    ref=conn.execute("SELECT task_id,revision,ids FROM task_reference WHERE provider=? AND scope=? AND k=?",expected[:3]).fetchone()
    if ref is None or (obj["task_id"],obj["revision"])!=ref[:2]:return False
    vals=json.loads(answer)
    if type(vals) is not list or not all(type(v) is str for v in vals):return False
    return Counter(v.strip() for v in vals)==Counter(json.loads(ref[2]))

def publish_proposal(local,provider,gate,dispatch,actor,receipt,payload,crash=False):
    return auth.publish(local,provider,gate,dispatch,actor,receipt,crash=crash,
                        semantic_check=lambda c,e,r: semantic_check(payload,c,e,r))
