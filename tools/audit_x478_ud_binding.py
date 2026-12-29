"""Independent source-led audit: no candidate model imports."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import resource
import time

ARMS = ("subject", "object_first", "lexical", "selective")

def read(path):
    rows = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.strip():
                if rows:
                    yield rows
                    rows = {}
                continue
            if line.startswith("#"):
                continue
            cols = line.split("\t")
            if cols[0].isdecimal():
                rows[int(cols[0])] = cols
        if rows:
            yield rows

def key(rows):
    payload = json.dumps([rows[i][1].casefold() for i in sorted(rows)],
                         ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()

def reference(sentence, event):
    return sorted({idx for idx, r in sentence.items()
                   for edge in r[8].split("|")
                   if edge.startswith(f"{event}:")
                   and edge.split(":")[1] in ("nsubj", "csubj")
                   and "xsubj" in edge.split(":")[2:]})

def audit(train, dev, source, report):
    excluded = {key(s) for p in (train, dev) for s in read(p)}
    expected = {}
    skipped = 0
    for index, s in enumerate(read(source)):
        k = key(s)
        if k in excluded:
            skipped += 1
            continue
        for i, token in s.items():
            if token[7].split(":")[0] == "xcomp" and int(token[6]) in s:
                expected[index, i] = (k, s, int(token[6]), reference(s, i))
    if skipped != report["excluded_sentences"]:
        raise ValueError("duplicate count mismatch")
    totals = Counter()
    for r in report["rows"]:
        ident = r["sentence_index"], r["event"]
        if ident not in expected:
            raise ValueError("unexpected or duplicate event")
        k, s, parent, ref = expected.pop(ident)
        if (r["sentence_sha256"], r["parent"], r["reference"]) != (k, parent, ref):
            raise ValueError("source/reference mismatch")
        cat = "unique" if len(ref) == 1 else "absent" if not ref else "multiple"
        totals[cat] += 1
        # Independently reconstruct legal anchor slots using parent chains,
        # without any information from the enhanced graph.
        slots = {role: [] for role in ("subject","obj","iobj","obl","ancestor_subject")}
        for i, row in s.items():
            rel = row[7].split(":")[0]
            if row[6] == str(parent):
                if rel in ("nsubj", "csubj"):
                    slots["subject"].append(i)
                elif rel in ("obj","iobj","obl"):
                    slots[rel].append(i)
        visited = {parent}
        cur = parent
        while not slots["subject"] and s[cur][7].split(":")[0] in ("xcomp", "conj"):
            nxt = int(s[cur][6])
            if nxt in visited or nxt not in s:
                break
            visited.add(nxt)
            cur = nxt
            subj = [i for i,row in s.items() if row[6] == str(cur) and row[7].split(":")[0] in ("nsubj","csubj")]
            if subj:
                slots["ancestor_subject"] = subj
                break
        if {k: sorted(v) for k,v in slots.items()} != r["candidates"]:
            raise ValueError("slot mismatch")
        anchors = set().union(*(set(ids) for ids in slots.values()))
        if cat == "unique":
            totals["candidate_ceiling"] += int(ref[0] in anchors)
        if set(r["proposals"]) != set(ARMS):
            raise ValueError("arm mismatch")
        for arm in ARMS:
            y = r["proposals"][arm]
            if y is not None and y not in anchors:
                raise ValueError("proposal outside grounded slots")
            label = "held" if y is None else "exact" if cat == "unique" and y == ref[0] else "wrong" if cat == "unique" else "unverified"
            totals[f"{arm}_{label}"] += 1
    if expected or dict(totals) != report["counts"]:
        raise ValueError("coverage or score mismatch")
    return len(report["rows"])

def main():
    p=argparse.ArgumentParser()
    for arg in ("train","dev","source","report"):
        p.add_argument("--"+arg, required=True)
    a=p.parse_args()
    started=time.process_time()
    payload=json.loads(Path(a.report).read_text())
    n=audit(a.train,a.dev,a.source,payload)
    import copy
    controls=[]
    for kind in ("reference","anchor","duplicate","score"):
        bad=copy.deepcopy(payload)
        if kind=="reference":
            bad["rows"][0]["reference"]=[-1]
        elif kind=="anchor":
            bad["rows"][0]["proposals"]["subject"]=-1
        elif kind=="duplicate":
            bad["rows"].append(bad["rows"][0])
        else:
            bad["counts"]["unique"]+=1
        try:
            audit(a.train,a.dev,a.source,bad)
        except ValueError:
            controls.append(kind)
    print(json.dumps({"rows":n,"mutants_rejected":controls,
                      "cpu_s":time.process_time()-started,
                      "rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}, sort_keys=True))
    if len(controls)!=4:
        raise SystemExit(1)
if __name__=="__main__":
    main()
