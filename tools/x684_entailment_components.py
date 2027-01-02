"""Input-leaf component capacity, no gold output fields selected."""
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from tools.x682_entailment_source import PINS, pairs
from tools.x671_qasc_source import QASC, SCIQ, open_pinned, norm, digest

def row_keys(row):
    i, q = row.get("id"), norm(row.get("question"))
    meta = row.get("meta")
    triples = meta.get("triples") if isinstance(meta, dict) else None
    if not isinstance(i,str) or not i or not q or not isinstance(triples,dict) or not triples:
        raise ValueError("row shape")
    if any(not re.fullmatch(r"sent[1-9][0-9]*", k) or not norm(v) for k,v in triples.items()):
        raise ValueError("leaf shape")
    return i,q,frozenset([q,*(norm(v) for v in triples.values())])

def read(raw, pin):
    size, sha = pin
    if len(raw)!=size or hashlib.sha1(f"blob {size}\0".encode()+raw).hexdigest()!=sha:
        raise ValueError("blob identity")
    return [row_keys(json.loads(line,object_pairs_hook=pairs)) for line in raw.splitlines()]

def assess(splits, prior):
    rows = [(s,i,q,keys) for s,rs in splits.items() for i,q,keys in rs]
    parent=list(range(len(rows)))
    def find(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    postings=defaultdict(list)
    for j,(s,i,q,keys) in enumerate(rows):
        for k in [("id",i),*(("text",k) for k in keys)]:
            if postings[k]:
                parent[find(j)]=find(postings[k][0])
            postings[k].append(j)
    groups=defaultdict(set)
    for j in range(len(rows)): groups[find(j)].add(j)
    # Independent traversal, expand each posting only once.
    unseen=set(range(len(rows))); visited_keys=set(); components=[]
    while unseen:
        stack=[unseen.pop()]; component=set(stack)
        while stack:
            _,i,_,keys=rows[stack.pop()]
            for k in [("id",i),*(("text",k) for k in keys)]:
                if k in visited_keys: continue
                visited_keys.add(k)
                for j in postings[k]:
                    if j in unseen:
                        unseen.remove(j); component.add(j); stack.append(j)
        components.append(component)
    if {frozenset(g) for g in components}!={frozenset(g) for g in groups.values()}:
        raise ValueError("component recount")
    ids=Counter(i for s,i,q,k in rows if s=="dev")
    questions=Counter(q for s,i,q,k in rows if s=="dev")
    flags=Counter(); counts=Counter(); eligible=[]; blocked=set()
    for g in groups.values():
        dev={j for j in g if rows[j][0]=="dev"}
        if not dev: continue
        reasons=[]
        if g-dev: reasons.append("other_split")
        if any(rows[j][3]&prior for j in g): reasons.append("prior_source")
        if any(ids[rows[j][1]]>1 or questions[rows[j][2]]>1 for j in dev):
            reasons.append("duplicate_dev")
        flags.update(reasons)
        if reasons: blocked.update(dev)
        else:
            counts[len(dev)]+=1
            eligible.append(sorted(rows[j][1] for j in dev))
    # Separately seed row exclusions and propagate through traversed components.
    seeds={j for j,(s,i,q,k) in enumerate(rows)
           if s!="dev" or k&prior or ids[i]>1 or questions[q]>1}
    recount={j for g in components if g&seeds for j in g if rows[j][0]=="dev"}
    if recount!=blocked: raise ValueError("exclusion recount")
    return dict(total_components=len(groups),dev_rows=len(splits["dev"]),
                eligible_rows=sum(map(len,eligible)),eligible_components=len(eligible),
                eligible_size_distribution=dict(counts),blocked_dev_rows=len(blocked),
                blocked_component_flags=dict(flags),eligible_components_sha256=digest(sorted(eligible)),
                capacity_gate=len(eligible)>=24,cohort_admission="HOLD",
                model_forwards=0,proof_fields_selected=0,label_fields_selected=0)

def main(root,qroot,sroot):
    splits={s:read((root/(s+".jsonl")).read_bytes(),pin) for s,pin in PINS.items()}
    prior=set()
    for s,pin in QASC.items():
        columns=["question"] if s=="test" else ["question","fact1","fact2"]
        for row in open_pinned(qroot,s,pin).read(columns=columns).to_pylist():
            prior.update(norm(v) for v in row.values())
    for s,pin in SCIQ.items():
        for row in open_pinned(sroot,s,pin).read(columns=["question","support"]).to_pylist():
            prior.update(norm(v) for v in row.values())
            if isinstance(row["support"],str):
                prior.update(norm(v) for v in re.split(r"(?<=[.!?])\s+",row["support"]))
    prior.discard("")
    return dict(prior_normalized_keys=len(prior),**assess(splits,prior))

if __name__=="__main__":
    print(json.dumps(main(*(Path(x) for x in sys.argv[1:4])),sort_keys=True))
