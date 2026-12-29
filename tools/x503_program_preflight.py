"""Source-only program-family split. Never read executed outcome or teacher columns."""
import argparse
import collections
import concurrent.futures
import hashlib
import json
import re
import urllib.request
from pathlib import Path

from x501_select import REVISION, MANIFEST_SHA, FIELDS

CAP = 32 * 1024**2
BASE = f"https://huggingface.co/datasets/uchicagobooth/SWE-Decision/resolve/{REVISION}/"
COLUMNS = ["id", "env", "objective", "split", "task"]
def digest(data):
    return hashlib.sha256(data).hexdigest()

def select(raw):
    if digest(raw) != MANIFEST_SHA:
        raise ValueError("manifest mismatch")
    stems = collections.defaultdict(dict)
    for item in json.loads(raw)["files"]:
        if item["task"] != "programming":
            continue
        f = {key: item[key] for key in FIELDS}
        match = re.fullmatch(r"data/(train|validation|test)/programming-v5-([0-9a-f]+)-0000\.parquet", f["path"])
        if match and match[1] in ("validation","test"):
            if match[1] != f["split"] or match[1] in stems[match[2]]:
                raise ValueError("duplicate or wrong split")
            stems[match[2]][match[1]] = f
    if len(stems) != 197 or any(len(x)!=2 for x in stems.values()):
        raise ValueError("unexpected source frame")
    order = sorted(stems, key=lambda x: digest(("X503-family-v1|"+x).encode()))
    selected = []
    for i, stem in enumerate(order):
        arm = "fit" if i < 48 else "tune" if i < 64 else "heldout"
        split = "test" if arm == "heldout" else "validation"
        selected.append({**stems[stem][split], "stem": stem, "arm": arm})
    total = sum(x["bytes"] for x in selected)
    if total > CAP:
        raise ValueError("transfer cap")
    return {"revision":REVISION,"manifest_sha256":MANIFEST_SHA,"bytes":total,"shards":selected}

def load_source(entry, root, fetch):
    import pyarrow.parquet as pq
    p = root / entry["path"]
    if not p.exists() and fetch:
        p.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(BASE + entry["path"], timeout=60) as response:
            raw = response.read(entry["bytes"] + 1)
        if len(raw) != entry["bytes"] or digest(raw)!=entry["sha256"]:
            raise ValueError("download integrity")
        p.write_bytes(raw)
    raw = p.read_bytes()
    if len(raw) != entry["bytes"] or digest(raw)!=entry["sha256"]:
        raise ValueError("source integrity")
    table = pq.ParquetFile(p)
    if table.metadata.num_rows != entry["rows"]:
        raise ValueError("row count mismatch")
    # No target columns requested; never execute content.
    rows = table.read(columns=COLUMNS).to_pylist()
    family = set()
    implementation = collections.defaultdict(list)
    seen = set()
    for r in rows:
        if r["task"]!="programming" or r["split"]!=entry["split"]:
            raise ValueError("row provenance")
        ident = re.fullmatch(r"programming:([^:]+):([^:]+)", r["id"])
        if not ident or r["id"] in seen:
            raise ValueError("row identity")
        seen.add(r["id"]); family.add(ident[1])
        if not r["env"].startswith("# Task documentation") or not r["objective"].startswith("# Selected test description"):
            raise ValueError("row source headings")
        # Full exact environment ID; do not claim semantic implementation equality.
        implementation[digest(r["env"].encode())].append((r["id"],digest(" ".join(r["objective"].split()).casefold().encode())))
    if len(family)!=1:
        raise ValueError("mixed family")
    fam = next(iter(family))
    chosen = min(implementation,key=lambda x:digest(("X503-env-v1|"+x).encode()))
    unique = {}
    for rid, obj in implementation[chosen]:
        if obj not in unique or digest(rid.encode()) < digest(unique[obj].encode()):
            unique[obj]=rid
    return {"family":fam,"stem":entry["stem"],"arm":entry["arm"],"rows":len(rows),
            "environments":len(implementation),"selected_env":chosen,"all_envs":sorted(implementation),
            "unique_tests":len(unique),"selected_rows":[[k,unique[k]] for k in sorted(unique)]}

def audit(selection, root, fetch):
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        records = list(pool.map(lambda f:load_source(f,root,fetch),selection["shards"]))
    families = [r["family"] for r in records]
    if len(set(families))!=len(families):
        raise ValueError("family overlap: stop")
    projects=[f.rsplit(".",1)[0] for f in families]
    if len(set(projects))!=len(projects):
        raise ValueError("project prefix overlap")
    dev_tests={o for r in records if r["arm"]!="heldout" for o,_ in r["selected_rows"]}
    excluded=0
    for r in records:
        if r["arm"]=="heldout":
            before=len(r["selected_rows"])
            r["selected_rows"]=[x for x in r["selected_rows"] if x[0] not in dev_tests]
            excluded+=before-len(r["selected_rows"])
            r["unique_tests"]=len(r["selected_rows"])
    owner = collections.defaultdict(set)
    for r in records:
        for e in r["all_envs"]: owner[e].add(r["arm"])
    if any(len(x)>1 for x in owner.values()):
        raise ValueError("exact source environment overlap")
    counts = collections.Counter(r["arm"] for r in records if r["unique_tests"]>=8)
    totals = collections.Counter()
    for r in records: totals[r["arm"]] += r["unique_tests"]
    return {"families":len(families),"distinct_project_prefixes":len(set(projects)),"heldout_exact_test_overlap_excluded":excluded,"distinct_exact_envs":len(owner),"raw_rows":sum(r["rows"] for r in records),
            "eligible_counts":dict(counts),"selected_test_counts":dict(totals),
            "admitted":counts["fit"]>=40 and counts["tune"]>=12 and counts["heldout"]>=128,
            "records":records}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("manifest",type=Path);p.add_argument("root",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--fetch",action="store_true")
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    s=select(a.manifest.read_bytes())
    (a.out/"shards.json").write_text(json.dumps(s,indent=2)+"\n")
    r=audit(s,a.root,a.fetch)
    (a.out/"source-audit.json").write_text(json.dumps(r,separators=(",",":"))+"\n")
    print(json.dumps({k:v for k,v in r.items() if k!="records"},indent=2))
