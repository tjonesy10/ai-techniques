"""X671: metadata and evidence-only QASC qualification, no label reads."""
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

QASC = {
    "train": (8134, 1967904, "b9a297b5ab55f1605c7682ffbb7042c26d7ecb9ff1e1aa5a820d4e791c8302d1"),
    "validation": (926, 223553, "d1ae34ae13c5fce2c55305372c203c6cdb789728d0d7e5ea2956d55bc33f40ae"),
    "test": (920, 158241, "495cfbd17abc1720b54785cdce68825104aaf60d7b8bdb2acac62157a31eb517"),
}
SCIQ = {
    "train": (11679,3993099,"19644360954006d06e9ad3df07bddb34f8535c081b831d48f604603c713ac167"),
    "validation": (1000,338503,"455dd9f1d725cd3ecbce369799a2fbbdbbfecf51ab84a86d56ba3370dc847b8a"),
    "test": (1000,342808,"3a719356a29b127fc54ef3c7f51a034db4bd105d5717215e8c85d2aa58d60667"),
}

def norm(s):
    if not isinstance(s,str):
        return ""
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC",s).casefold()))

def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",",":")).encode()).hexdigest()

def open_pinned(root, name, pin):
    import pyarrow.parquet as pq
    path = root / (name+".parquet")
    n,size,sha=pin
    if path.stat().st_size != size or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
        raise ValueError("byte identity failure: "+name)
    p=pq.ParquetFile(path)
    if p.metadata.num_rows!=n:
        raise ValueError("row count failure: "+name)
    return p

def extract(row):
    ident=row["id"]
    q=norm(row["question"])
    f1,f2=norm(row["fact1"]),norm(row["fact2"])
    choices=row["choices"]
    if not isinstance(choices,dict) or set(choices)!={"text","label"}:
        return None
    ts,labels=choices["text"],choices["label"]
    if (not isinstance(ident,str) or not ident or not q or not f1 or not f2
        or f1==f2 or labels!=list("ABCDEFGH") or len(ts)!=8
        or len({norm(x) for x in ts})!=8 or not all(norm(x) for x in ts)):
        return None
    return ident,q,frozenset((q,f1,f2))

def partition(train, dev, blocked):
    """Both sides of normalized source intersections are quarantined."""
    groups={"train":train,"validation":dev}
    universe={s:set().union(*(r[2] for r in rows)) for s,rows in groups.items()}
    out={}
    for split,rows in groups.items():
        other="validation" if split=="train" else "train"
        dup=Counter(r[1] for r in rows)
        reasons=Counter()
        eligible=[]
        for ident,q,keys in rows:
            flags=[]
            if keys & blocked: flags.append("prior_source")
            if keys & universe[other]: flags.append("cross_split")
            if dup[q]>1: flags.append("duplicate_question")
            reasons.update(flags)
            if not flags: eligible.append(ident)
        # Second implementation: explicitly union row exclusions per criterion.
        excluded=({r[0] for r in rows if any(k in blocked for k in r[2])}
                 |{r[0] for r in rows if any(k in universe[other] for k in r[2])}
                 |{r[0] for r in rows if sum(r[1]==x[1] for x in rows)>1})
        if set(eligible)!={r[0] for r in rows}-excluded:
            raise ValueError("recount mismatch")
        out[split]={"valid":len(rows),"eligible":len(eligible),
                    "quarantined":len(rows)-len(eligible),"flags":dict(reasons),
                    "eligible_ids_sha256":digest(sorted(eligible))}
    return out

def main(qroot,sroot):
    import pyarrow as pa
    qb={n:open_pinned(qroot,n,p) for n,p in QASC.items()}
    sb={n:open_pinned(sroot,n,p) for n,p in SCIQ.items()}
    for p in qb.values():
        schema=p.schema_arrow
        for field in ("id","question","fact1","fact2","answerKey","combinedfact","formatted_question"):
            if not pa.types.is_string(schema.field(field).type):
                raise ValueError("schema "+field)
        choice=schema.field("choices").type
        if not pa.types.is_struct(choice) or set(x.name for x in choice)!={"text","label"}:
            raise ValueError("choice schema")
        for x in choice:
            if not pa.types.is_list(x.type) or not pa.types.is_string(x.type.value_type):
                raise ValueError("choice type")
    blocked={norm(v) for p in sb.values() for row in p.read(columns=["question","support"]).to_pylist() for v in row.values()}-{""}
    ids=[]
    for row in qb["test"].read(columns=["id","question"]).to_pylist():
        if not row["id"] or not norm(row["question"]): raise ValueError("test shape")
        ids.append(row["id"]); blocked.add(norm(row["question"]))
    groups={}; bad={}
    for s in ("train","validation"):
        groups[s]=[]; bad[s]=0
        for row in qb[s].read(columns=["id","question","choices","fact1","fact2"]).to_pylist():
            ids.append(row["id"])
            parsed=extract(row)
            if parsed is None: bad[s]+=1
            else: groups[s].append(parsed)
    if len(ids)!=len(set(ids)) or any(not isinstance(i,str) or not i for i in ids):
        raise ValueError("duplicate or invalid IDs")
    result=partition(groups["train"],groups["validation"],blocked)
    gate=result["train"]["eligible"]>=100 and result["validation"]["eligible"]>=24
    return {"byte_row_schema_ids_verified":True,"invalid":bad,"partitions":result,
            "test_questions_only":len(ids)-QASC["train"][0]-QASC["validation"][0],
            "qualified":gate,"labels_read":0,"model_forwards":0}

if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),indent=2,sort_keys=True))
