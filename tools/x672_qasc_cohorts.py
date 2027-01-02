"""Blind QASC cohort and prompt freeze; receipt stores hashes, not source text."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from tools.x671_qasc_source import QASC, SCIQ, digest, extract, norm, open_pinned

EXPECTED = "e61b87e4931d255b9c3fb81c7b8d549386c16cc7c1549a3b33407cc047f2f9e6"

def eligible(qroot,sroot):
    q={s:open_pinned(qroot,s,p) for s,p in QASC.items()}
    s={n:open_pinned(sroot,n,p) for n,p in SCIQ.items()}
    blocked={norm(v) for p in s.values() for r in p.read(columns=["question","support"]).to_pylist() for v in r.values()}-{""}
    blocked.update(norm(r["question"]) for r in q["test"].read(columns=["question"]).to_pylist())
    cols=["id","question","choices","fact1","fact2"]
    train=[x for r in q["train"].read(columns=cols).to_pylist() if (x:=extract(r))]
    train_keys=set().union(*(r[2] for r in train))
    pairs=[(r,x) for r in q["validation"].read(columns=cols).to_pylist() if (x:=extract(r))]
    counts=Counter(x[1] for _,x in pairs)
    rows={x[0]:r for r,x in pairs if counts[x[1]]==1 and not (x[2]&(blocked|train_keys))}
    if len(rows)!=756 or digest(sorted(rows))!=EXPECTED:
        raise ValueError("X671 eligible roster mismatch")
    return rows

def components(keys_by_id):
    """Union-find plus independently implemented traversal."""
    roots={i:i for i in keys_by_id}
    def find(i):
        while roots[i]!=i:
            roots[i]=roots[roots[i]];i=roots[i]
        return i
    inverted=defaultdict(list)
    for i,keys in keys_by_id.items():
        for k in keys: inverted[k].append(i)
    for ids in inverted.values():
        for i in ids[1:]:
            roots[find(i)]=find(ids[0])
    groups=defaultdict(list)
    for i in roots: groups[find(i)].append(i)
    actual=sorted(tuple(sorted(g)) for g in groups.values())
    # BFS visits key nodes once, deduplicating a whole component.
    remaining=set(keys_by_id); audit=[]; seen_keys=set()
    while remaining:
        root=min(remaining); remaining.remove(root); queue=[root]; members=[]
        while queue:
            i=queue.pop();members.append(i)
            for k in keys_by_id[i]-seen_keys:
                seen_keys.add(k)
                for j in inverted[k]:
                    if j in remaining:remaining.remove(j);queue.append(j)
        audit.append(tuple(sorted(members)))
    if actual!=sorted(audit):raise ValueError("component discrepancy")
    return actual

def canonical(row):
    opts=sorted(row["choices"]["text"],key=lambda x:(norm(x),x))
    return [row["question"],row["fact1"],row["fact2"],opts]

def prompt(row,condition,reverse):
    q,f1,f2,opts=canonical(row)
    clean=lambda s:" ".join(s.split())
    order=list(range(8))[::-1 if reverse else 1]
    evidence={"both":[f1,f2],"fact1":[f1],"fact2":[f2],"none":[]}[condition]
    text=["Choose the best answer to the question using the evidence if provided."]
    text.extend(f"Fact {i+1}: {clean(f)}" for i,f in enumerate(evidence))
    text.append("Question: "+clean(q))
    text.extend(f"{c}. {clean(opts[i])}" for c,i in zip("ABCDEFGH",order))
    text.append("Answer:")
    return " | ".join(text),order

def literal(row):
    _,f1,f2,opts=canonical(row)
    matches=[i for i,o in enumerate(opts) if any(" "+norm(o)+" " in " "+norm(f)+" " for f in (f1,f2))]
    return matches[0] if len(matches)==1 else None

def make(rows,nqual=12,nreserve=48):
    keys={i:extract(r)[2] for i,r in rows.items()}
    groups=components(keys)
    ranked=sorted(groups,key=lambda g:(digest(list(g)),g))
    if len(ranked)<nqual+nreserve:raise ValueError("insufficient disjoint components")
    selected=[];seen=set()
    for idx,g in enumerate(ranked[:nqual+nreserve]):
        i=min(g,key=lambda i:(digest(canonical(rows[i])),i));r=rows[i]
        if seen & keys[i]:raise ValueError("selected overlap")
        seen.update(keys[i])
        views=[]
        for cond in ("both","fact1","fact2","none"):
            for rev in (False,True):
                p,o=prompt(r,cond,rev)
                import hashlib
                views.append(dict(condition=cond,reverse=rev,order=o,prompt_sha256=hashlib.sha256(p.encode()).hexdigest(),utf8_bytes=len(p.encode())))
        selected.append(dict(id=i,cohort="qualification" if idx<nqual else "reserve",
                             component_sha256=digest(list(g)),component_size=len(g),
                             content_sha256=digest(canonical(r)),literal=literal(r),views=views))
    all_hashes=[v["prompt_sha256"] for r in selected for v in r["views"]]
    if len(all_hashes)!=len(set(all_hashes)):raise ValueError("duplicate prompt digest")
    return dict(eligible_ids_sha256=digest(sorted(rows)),eligible_rows=len(rows),
                groups=len(groups),group_sizes=dict(sorted(Counter(map(len,groups)).items())),
                membership_sha256=digest([list(g) for g in groups]),
                qualification=nqual,reserve=nreserve,unused_rows=len(rows)-len(selected),
                selected=selected,labels_read=0,model_forwards=0)

def verify(receipt,rows,nqual=12,nreserve=48):
    if receipt!=make(rows,nqual,nreserve):raise ValueError("manifest mismatch")
    return True

if __name__=="__main__":
    data=eligible(Path(sys.argv[1]),Path(sys.argv[2]))
    if len(sys.argv)==4:
        verify(json.loads(Path(sys.argv[3]).read_text()),data)
        print("VALID: exact QASC cohort and prompt replay")
    else:print(json.dumps(make(data),sort_keys=True,indent=2))
