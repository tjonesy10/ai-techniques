"""Recover source-anchored xcomp subject proposals from basic UD only."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import resource
import time

ARMS = ("subject", "object_first", "lexical", "selective")
ROLES = ("subject", "obj", "iobj", "obl", "ancestor_subject")

def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                      separators=(",", ":")).encode()).hexdigest()

@dataclass(frozen=True)
class Token:
    id: int
    form: str
    lemma: str
    pos: str
    head: int
    rel: str

def sentences(path):
    """Return basic token object and separate annotation map; never use MISC."""
    for block in Path(path).read_text().split("\n\n"):
        data = [line.split("\t") for line in block.splitlines()
                if line and not line.startswith("#") and line.split("\t", 1)[0].isdigit()]
        if not data:
            continue
        tokens = {int(r[0]): Token(int(r[0]), r[1], r[2], r[3], int(r[6]), r[7]) for r in data}
        key = digest([t.form.casefold() for t in tokens.values()])
        annotations = {int(r[0]): r[8] for r in data}
        yield key, tokens, annotations

def targets(annotations, event):
    result = set()
    for anchor, deps in annotations.items():
        for edge in deps.split("|"):
            head, sep, rel = edge.partition(":")
            if sep and head == str(event) and rel.split(":")[0] in ("nsubj", "csubj") and "xsubj" in rel.split(":")[1:]:
                result.add(anchor)
    return sorted(result)

def candidate_slots(tokens, event):
    parent_id = tokens[event].head
    slots = {role: [] for role in ROLES}
    if parent_id not in tokens:
        return slots
    def children(head, relations):
        return sorted(t.id for t in tokens.values()
                      if t.head == head and t.rel.split(":")[0] in relations)
    slots["subject"] = children(parent_id, {"nsubj", "csubj"})
    for role in ("obj", "iobj", "obl"):
        slots[role] = children(parent_id, {role})
    seen = {parent_id}
    p = parent_id
    # Only follow explicitly shared subject constructions. Parent object
    # control is not automatically propagated through another xcomp.
    while not slots["subject"] and tokens[p].rel.split(":")[0] in ("xcomp", "conj"):
        p = tokens[p].head
        if p not in tokens or p in seen:
            break
        seen.add(p)
        subj = children(p, {"nsubj", "csubj"})
        if subj:
            slots["ancestor_subject"] = subj
            break
    return slots

def frame(tokens, event, slots):
    parent = tokens[tokens[event].head]
    voice = any(t.head == parent.id and t.rel == "nsubj:pass" for t in tokens.values())
    pooled = (parent.pos, tokens[event].pos, voice, tuple(len(slots[r]) for r in ROLES))
    return pooled, (parent.lemma.casefold(), *pooled)

def unique(slots, role):
    return slots[role][0] if len(slots.get(role, [])) == 1 else None

def baseline(slots, roles):
    for role in roles:
        if slots[role]:
            return unique(slots, role)
    return None

def fit(path):
    pool, specific, seen = defaultdict(Counter), defaultdict(Counter), set()
    rows = 0
    for key, tokens, annotations in sentences(path):
        seen.add(key)
        for event, t in tokens.items():
            if t.rel.split(":")[0] != "xcomp" or t.head not in tokens:
                continue
            slots = candidate_slots(tokens, event)
            truth = targets(annotations, event)
            roles = [r for r in ROLES if len(truth) == 1 and unique(slots, r) == truth[0]]
            label = roles[0] if len(roles) == 1 else "hold"
            p, s = frame(tokens, event, slots)
            pool[p][label] += 1
            specific[s][label] += 1
            rows += 1
    return pool, specific, seen, rows

def predict(tokens, event, pool, specific):
    slots = candidate_slots(tokens, event)
    p, s = frame(tokens, event, slots)
    subject = baseline(slots, ("subject", "ancestor_subject"))
    obj = baseline(slots, ("obj", "iobj", "subject", "ancestor_subject"))
    counts = specific.get(s, Counter())
    broad = pool.get(p, Counter())
    def choose(c, minimum, fraction):
        total = sum(c.values())
        if total < minimum:
            return None, False
        role, n = sorted(c.items(), key=lambda x: (-x[1], x[0]))[0]
        if n / total < fraction:
            return None, False
        return unique(slots, role), True
    learned, qualified = choose(counts, 3, .8)
    if not qualified:
        learned, qualified = choose(broad, 5, .8)
    conservative, _ = choose(counts, 5, .95)
    # Agreement with a cheap, independently specified grammatical default.
    if conservative != obj:
        conservative = None
    return slots, {"subject": subject, "object_first": obj,
                   "lexical": learned, "selective": conservative}

def evaluate(path, model, excluded):
    pool, specific = model
    rows = []
    dup = 0
    for index, (key, tokens, annotations) in enumerate(sentences(path)):
        if key in excluded:
            dup += 1
            continue
        for event, t in tokens.items():
            if t.rel.split(":")[0] != "xcomp" or t.head not in tokens:
                continue
            slots, proposals = predict(tokens, event, pool, specific)
            rows.append({"sentence_index": index, "sentence_sha256": key, "event": event,
                         "parent": t.head, "candidates": slots, "proposals": proposals,
                         "reference": targets(annotations, event)})
    return rows, dup

def score(rows):
    counts = Counter()
    for r in rows:
        ref = r["reference"]
        cat = "unique" if len(ref) == 1 else "absent" if not ref else "multiple"
        counts[cat] += 1
        if cat == "unique":
            counts["candidate_ceiling"] += any(ref[0] in ids for ids in r["candidates"].values())
        for arm, y in r["proposals"].items():
            counts[arm + "_" + ("held" if y is None else "exact" if [y] == ref else "unverified" if cat != "unique" else "wrong")] += 1
    return dict(sorted(counts.items()))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", required=True); ap.add_argument("--dev", required=True)
    ap.add_argument("--eval", required=True); ap.add_argument("--output", required=True)
    ap.add_argument("--dev-mode", action="store_true")
    args = ap.parse_args()
    start = time.process_time()
    pool, specific, seen, n = fit(args.train)
    after_fit = time.process_time()
    if not args.dev_mode:
        seen |= {k for k, _, _ in sentences(args.dev)}
    rows, dup = evaluate(args.eval, (pool, specific), seen)
    after_eval = time.process_time()
    payload = {"rows": rows, "excluded_sentences": dup, "training_rows": n,
               "pooled_frames": len(pool), "specific_frames": len(specific), "counts": score(rows)}
    Path(args.output).write_text(json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n")
    print(json.dumps({"counts": payload["counts"], "excluded_sentences": dup, "rows": len(rows),
        "training_rows": n, "pooled_frames": len(pool), "specific_frames": len(specific),
        "fit_cpu_s": after_fit - start, "eval_cpu_s": after_eval - after_fit,
        "total_cpu_s": time.process_time()-start, "rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "sha256": hashlib.sha256(Path(args.output).read_bytes()).hexdigest()}, sort_keys=True))

if __name__ == "__main__":
    main()
