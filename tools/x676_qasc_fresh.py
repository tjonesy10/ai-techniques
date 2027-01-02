"""Extend the closed cohort by deterministic component rank, without labels."""
import copy
import json
import sys
from pathlib import Path
from tools import x672_qasc_cohorts as q
from tools import x673_qasc_receipt as old
from tools.x671_qasc_source import digest, extract

def make(rows, original):
    expanded = q.make(rows, nqual=72, nreserve=13)
    if expanded["groups"] != 85 or expanded["eligible_rows"] != 756:
        raise ValueError("source roster")
    for k in ("membership_sha256", "eligible_ids_sha256", "eligible_rows", "groups"):
        if expanded[k] != original[k]:
            raise ValueError("original source roster")
    prefix = copy.deepcopy(expanded["selected"][:60])
    for i, r in enumerate(prefix):
        r["cohort"] = "qualification" if i < 12 else "reserve"
    if prefix != original["selected"]:
        raise ValueError("closed roster changed")
    new = expanded["selected"][60:]
    keys = {i: extract(r)[2] for i,r in rows.items()}
    groups = q.components(keys)
    group_by_digest = {digest(list(g)): g for g in groups}
    closed_keys, fresh_keys = set(), set()
    old_groups = {r["component_sha256"] for r in prefix}
    new_groups = {r["component_sha256"] for r in new}
    if len(old_groups)!=60 or len(new_groups)!=25 or old_groups & new_groups or old_groups | new_groups != set(group_by_digest):
        raise ValueError("component partition")
    for r in prefix + new:
        grp = group_by_digest[r["component_sha256"]]
        if r["id"] not in grp:
            raise ValueError("representative outside component")
        target = closed_keys if r["component_sha256"] in old_groups else fresh_keys
        target.update(k for i in grp for k in keys[i])
    if closed_keys & fresh_keys:
        raise ValueError("component key overlap")
    h_old = {v["prompt_sha256"] for r in prefix for v in r["views"]}
    h_new = {v["prompt_sha256"] for r in new for v in r["views"]}
    if len(h_old)!=480 or len(h_new)!=200 or h_old & h_new:
        raise ValueError("prompt overlap")
    return {"prior_manifest_sha256":old.PIN,"membership_sha256":expanded["membership_sha256"],
            "eligible_rows":len(rows),"closed_components":60,"fresh_components":25,
            "closed_component_rows":sum(len(group_by_digest[k]) for k in old_groups),
            "fresh_component_rows":sum(len(group_by_digest[k]) for k in new_groups),
            "shared_normalized_keys":0,"qualification":12,"reserve":13,
            "prompt_hashes":200,"labels_read":0,"model_forwards":0,"selected":new}

def controls(raw):
    base=old.strict_json(raw)
    yield "duplicate_key", b'{"reserve":13,'+raw.lstrip()[1:]
    for name in ("reuse_component","content_hash","prompt_hash","choice_order","cohort_swap","bool_count"):
        b=copy.deepcopy(base)
        r=b["selected"][0]
        if name=="reuse_component": r["component_sha256"]=b["selected"][1]["component_sha256"]
        if name=="content_hash": r["content_sha256"]="0"*64
        if name=="prompt_hash": r["views"][0]["prompt_sha256"]="0"*64
        if name=="choice_order": r["views"][0]["order"].reverse()
        if name=="cohort_swap": r["cohort"],b["selected"][12]["cohort"]=b["selected"][12]["cohort"],r["cohort"]
        if name=="bool_count": b["labels_read"]=False
        yield name,old.render(b)

def verify(raw, expected):
    if raw != expected or not old.wire_equal(raw,expected):
        raise ValueError("fresh receipt differs from canonical source replay")
    outcomes={name:not old.wire_equal(mutated,expected) for name,mutated in controls(raw)}
    if len(outcomes)!=7 or not all(outcomes.values()):
        raise ValueError("corruption control failed")
    return outcomes

def main(qroot,sroot,previous,out):
    old.admit(previous,qroot,sroot)
    prior=old.strict_json(previous.read_bytes())
    expected=old.render(make(q.eligible(qroot,sroot),prior))
    if out.exists():
        raw=out.read_bytes()
    else:
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(expected)
        raw=out.read_bytes()
    result=verify(raw,expected)
    receipt=old.strict_json(raw)
    print(json.dumps({"sha256":old.sha(raw),"bytes":len(raw),"controls":result,
                      **{k:v for k,v in receipt.items() if k!="selected"}},sort_keys=True))
if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
