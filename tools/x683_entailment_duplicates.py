"""Diagnose source ID multiplicity; no gold fields selected."""
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from tools.x682_entailment_source import PINS, pairs
from tools.x671_qasc_source import QASC, SCIQ, open_pinned, norm, digest


def read(raw, pin):
    size, sha = pin
    if len(raw) != size or hashlib.sha1(f"blob {size}\0".encode() + raw).hexdigest() != sha:
        raise ValueError("blob identity")
    rows = []
    for line in raw.splitlines():
        row = json.loads(line, object_pairs_hook=pairs)
        i, q = row.get("id"), norm(row.get("question"))
        if not isinstance(i, str) or not i or not q:
            raise ValueError("question shape")
        rows.append((i, q))
    return rows


def assess(splits, old):
    census, keysets = {}, {}
    for s, rows in splits.items():
        groups = defaultdict(list)
        for i, q in rows:
            groups[i].append(q)
        repeated = [qs for qs in groups.values() if len(qs) > 1]
        same = sum(len(set(qs)) == 1 for qs in repeated)
        keysets[s] = set(groups), {q for i, q in rows}
        census[s] = dict(rows=len(rows), distinct_ids=len(groups),
                         duplicate_id_groups=len(repeated),
                         duplicate_id_rows=sum(map(len, repeated)),
                         duplicate_same_question=same,
                         duplicate_different_question=len(repeated)-same,
                         duplicate_question_groups=sum(n>1 for n in Counter(q for i,q in rows).values()))
        # Independent sorted-run recount of multiplicity and question variation.
        from itertools import groupby
        sorted_groups = [list(g) for _,g in groupby(sorted(rows), key=lambda r:r[0])]
        other = [g for g in sorted_groups if len(g)>1]
        if (len(other),sum(map(len,other)),sum(g[0][1]==g[-1][1] for g in other)) != (
            len(repeated),sum(map(len,repeated)),same):
            raise ValueError("duplicate recount")
    overlap = {}
    for a,b in (("train","dev"),("train","test"),("dev","test")):
        overlap[a+"_"+b] = dict(ids=len(keysets[a][0]&keysets[b][0]),
                                questions=len(keysets[a][1]&keysets[b][1]))
    rows = splits["dev"]
    ci,cq=Counter(i for i,q in rows),Counter(q for i,q in rows)
    oi=keysets["train"][0]|keysets["test"][0]
    oq=keysets["train"][1]|keysets["test"][1]
    flags=Counter()
    eligible=[]
    for i,q in rows:
        reasons=[k for k,v in (("dev_id",ci[i]>1),("dev_question",cq[q]>1),
                              ("other_id",i in oi),("other_question",q in oq),
                              ("prior_question",q in old)) if v]
        flags.update(reasons)
        if not reasons: eligible.append(i)
    # Independent row-index set subtraction; no first-occurrence deduplication.
    blocked={j for j,(i,q) in enumerate(rows) if i in oi or q in oq or q in old}
    blocked|={j for j,(i,q) in enumerate(rows) if any(j!=k and (i==ii or q==qq)
                for k,(ii,qq) in enumerate(rows))}
    if sorted(eligible)!=sorted(i for j,(i,q) in enumerate(rows) if j not in blocked):
        raise ValueError("eligibility recount")
    return dict(census=census,overlap=overlap,flags=dict(flags),
                provisional_dev_eligible=len(eligible),quarantined_dev_rows=len(blocked),
                provisional_id_digest=digest(sorted(eligible)),question_only_gate=len(eligible)>=24,
                cohort_admission="HOLD",model_forwards=0,proof_fields_selected=0,label_fields_selected=0)


def main(root,qroot,sroot):
    splits={s:read((root/(s+".jsonl")).read_bytes(),pin) for s,pin in PINS.items()}
    old={norm(q) for path,pins in [(qroot,QASC),(sroot,SCIQ)] for name,pin in pins.items()
         for q in open_pinned(path,name,pin).read(columns=["question"]).column("question").to_pylist()}
    return assess(splits,old)


if __name__=="__main__":
    print(json.dumps(main(*(Path(x) for x in sys.argv[1:4])),sort_keys=True))
