"""Strict persisted X672 receipt re-admission, no change to selection."""
import copy
import hashlib
import json
import sys
from pathlib import Path
from tools import x672_qasc_cohorts as prior

PIN = "0bae65484b56c598be6dabbe979cc645357ef9077ae956d9ff3c46a730514ffb"
GEN = "b6073777cc0f64b44475e0820fb1344190975d391a744f141713e7a38e83ba82"
def sha(b):return hashlib.sha256(b).hexdigest()
def strict_json(raw):
    def unique(pairs):
        out={}
        for key,value in pairs:
            if key in out:raise ValueError("duplicate JSON key")
            out[key]=value
        return out
    def reject(v):raise ValueError("nonfinite JSON")
    return json.loads(raw,object_pairs_hook=unique,parse_constant=reject)
def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def wire_equal(raw,expected):
    try:
        return canonical(strict_json(raw))==canonical(strict_json(expected))
    except (ValueError,TypeError,UnicodeError):
        return False
def render(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def corruptions(raw):
    base=strict_json(raw)
    yield "duplicate_key",b'{"eligible_rows":756,'+raw.lstrip()[1:]
    yield "nonfinite",raw.replace(b'"eligible_rows": 756',b'"eligible_rows": NaN',1)
    for name in ("bool_as_int","count","prompt_hash","cohort_swap"):
        b=copy.deepcopy(base)
        if name=="bool_as_int":b["labels_read"]=False
        if name=="count":b["group_sizes"][next(iter(b["group_sizes"]))]+=1
        if name=="prompt_hash":b["selected"][0]["views"][0]["prompt_sha256"]="0"*64
        if name=="cohort_swap":b["selected"][0]["cohort"],b["selected"][12]["cohort"]=b["selected"][12]["cohort"],b["selected"][0]["cohort"]
        yield name,render(b)
def admit(manifest,qroot,sroot):
    raw=manifest.read_bytes()
    if len(raw)!=192230 or sha(raw)!=PIN:raise ValueError("manifest identity")
    if sha(Path(prior.__file__).read_bytes())!=GEN:raise ValueError("generator identity")
    expected=render(prior.make(prior.eligible(qroot,sroot)))
    if raw!=expected or not wire_equal(raw,expected):raise ValueError("wire mismatch")
    received=strict_json(raw)
    outcomes={name:{"hash_rejected":sha(b)!=PIN,"wire_rejected":not wire_equal(b,expected)} for name,b in corruptions(raw)}
    if len(outcomes)!=6 or not all(all(x.values()) for x in outcomes.values()):raise ValueError("corruption control")
    return {"admitted":True,"original_manifest_sha256":sha(raw),"regenerated_sha256":sha(expected),
            "wire_equal":True,"controls":outcomes,"qualification":received["qualification"],
            "reserve":received["reserve"],"prompt_hashes":sum(len(i["views"]) for i in received["selected"]),
            "labels_read":0,"model_forwards":0}
if __name__=="__main__":
    print(json.dumps(admit(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
