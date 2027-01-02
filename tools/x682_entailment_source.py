"""Source identity and question-only overlap, never inspect proof/answer fields."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from tools.x671_qasc_source import QASC, SCIQ, open_pinned, norm, digest

PINS = {
    'train': (6861525, '82335c340bac391c83015aef522e56ef40d6f263'),
    'dev': (970998, 'd4a519c581b7d7737b75c0ceaa70c8365feb1233'),
    'test': (1827479, 'a0c64843ae49f789d74758bf143dcccf8dcf8ba5'),
}

def pairs(xs):
    result = {}
    for k,v in xs:
        if k in result: raise ValueError("duplicate JSON key")
        result[k] = v
    return result

def read_source(raw, pin):
    size, gitsha = pin
    if len(raw) != size or hashlib.sha1(f"blob {size}\0".encode()+raw).hexdigest()!=gitsha:
        raise ValueError("blob identity")
    rows = []
    for line in raw.splitlines():
        d=json.loads(line, object_pairs_hook=pairs)
        i,q=d.get("id"), norm(d.get("question"))
        if not isinstance(i,str) or not i or not q: raise ValueError("question shape")
        rows.append((i,q))
    if len({i for i,q in rows})!=len(rows): raise ValueError("duplicate ID")
    return rows

def assess(splits, old):
    d = splits["dev"]
    others = splits["train"] + splits["test"]
    oi,oq = {i for i,q in others}, {q for i,q in others}
    dup = Counter(q for i,q in d)
    blocked = {
        "split_id": {i for i,q in d if i in oi},
        "split_question": {i for i,q in d if q in oq},
        "prior_question": {i for i,q in d if q in old},
        "dev_duplicate": {i for i,q in d if dup[q]>1},
    }
    eligible = {i for i,q in d} - set.union(*blocked.values())
    recount = {i for i,q in d if i not in oi and q not in oq and q not in old and sum(q==qq for ii,qq in d)==1}
    if eligible != recount: raise ValueError("recount")
    return dict(counts={s:len(r) for s,r in splits.items()}, exclusions={k:len(v) for k,v in blocked.items()},
                eligible=len(eligible), eligible_ids_sha256=digest(sorted(eligible)), quarantined=len(d)-len(eligible),
                question_only_gate=len(eligible)>=24, cohort_admission="HOLD", model_forwards=0, proof_fields_read=0, label_fields_read=0)

def main(root, qroot, sroot):
    splits={}; receipts={}
    for split,pin in PINS.items():
        raw=(root/(split+'.jsonl')).read_bytes()
        splits[split]=read_source(raw,pin)
        receipts[split]={"size":len(raw),"blob_sha1":pin[1],"sha256":hashlib.sha256(raw).hexdigest()}
    old={norm(q) for path,pins in [(qroot,QASC),(sroot,SCIQ)] for name,pin in pins.items()
         for q in open_pinned(path,name,pin).read(columns=["question"]).column("question").to_pylist()}
    return dict(source_receipts=receipts, **assess(splits,old))

if __name__=="__main__":
    result=main(*(Path(x) for x in sys.argv[1:4]))
    print(json.dumps(result,sort_keys=True))
