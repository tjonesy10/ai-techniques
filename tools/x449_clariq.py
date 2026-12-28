"""ClariQ bounded candidate recovery from actual recorded clarification replies."""
import argparse
import csv
import hashlib
import json
import re
import resource
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HASHES = {
    "train": "65d3da13b2d6ea77e7eaa45290894ffc162a5bd000e7640decd1b0a272a6e9d1",
    "dev": "68d2a5f87eab73721979b5f45f64099a9b2f080db1d0ce4b979d9daa4249906e",
}


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def norm(value):
    return " ".join(re.findall(r"\w+", value.casefold()))


def load(path, split):
    p = path / (split + ".tsv")
    assert hashlib.sha256(p.read_bytes()).hexdigest() == HASHES[split]
    with p.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def select(rows, blocked_ids=(), blocked_text=(), one=False):
    topics = defaultdict(list)
    for r in rows:
        topics[r["topic_id"]].append(r)
    cases, audit = [], Counter()
    for topic, rs in sorted(topics.items()):
        request = rs[0]["initial_request"]
        if topic in blocked_ids or norm(request) in blocked_text:
            audit["overlap_topics"] += 1
            continue
        if len({r["initial_request"] for r in rs}) != 1:
            audit["conflicting_request"] += 1
            continue
        facets = defaultdict(set)
        for r in rs:
            facets[r["facet_id"]].add(r["facet_desc"])
        if len(facets) < 2 or any(len(x) != 1 for x in facets.values()):
            audit["insufficient_catalog_topics"] += 1
            continue
        catalog = sorted((k, next(iter(v))) for k, v in facets.items())
        questions = defaultdict(list)
        for r in rs:
            if r["question"].strip() and r["answer"].strip():
                questions[r["question_id"]].append(r)
        complete = []
        for qid, qrs in questions.items():
            question = {r["question"] for r in qrs}
            answers = defaultdict(set)
            for r in qrs:
                answers[r["facet_id"]].add(r["answer"])
            if (len(question) != 1 or set(answers) != set(facets)
                    or any(len(v) != 1 for v in answers.values())):
                audit["incomplete_or_conflicting_questions"] += 1
                continue
            complete.append((qid, next(iter(question)), answers))
        if not complete:
            audit["no_complete_question_topics"] += 1
            continue
        audit["eligible_topics"] += 1
        complete.sort(key=lambda x: digest(topic + "|" + x[0]))
        for qid, question, answers in complete[:1] if one else complete:
            for fid, _ in catalog:
                cases.append(dict(topic=topic, question_id=qid, request=request, question=question,
                                  answer=next(iter(answers[fid])), gold=fid, catalog=catalog))
    return cases, dict(audit)


def fit_vectors(cases):
    corpus = sorted({s for c in cases for s in (
        c["request"], c["question"], c["answer"], *(v for _, v in c["catalog"]))})
    models = [
        TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
        TfidfVectorizer(analyzer="char", ngram_range=(3, 5), sublinear_tf=True),
    ]
    for m in models:
        m.fit(corpus)
    return models


def features(cases, models):
    candidates, fields, labels, offsets = [], [[], [], []], [], [0]
    for c in cases:
        for fid, desc in c["catalog"]:
            candidates.append(desc)
            for f, key in zip(fields, ("request", "question", "answer")):
                f.append(c[key])
            labels.append(fid == c["gold"])
        offsets.append(len(labels))
    cn = [set(norm(s).split()) for s in candidates]
    blocks = []
    for values in fields:
        cos = []
        for m in models:
            cos.append(np.asarray(m.transform(candidates).multiply(m.transform(values)).sum(axis=1)).ravel())
        other = []
        for a, b in zip(cn, (set(norm(s).split()) for s in values)):
            n = len(a & b)
            other.append([n / max(1, len(a | b)), n / max(1, len(a)), n / max(1, len(b))])
        blocks.append(np.column_stack([*cos, np.asarray(other)]))
    first = [norm(s).split()[:1] for s in fields[-1]]
    yes = np.asarray([x == ["yes"] for x in first], dtype=float)
    no = np.asarray([x == ["no"] for x in first], dtype=float)
    allf = np.column_stack([*blocks, yes, no, blocks[1]*yes[:, None], blocks[1]*no[:, None]])
    return allf, np.asarray(labels, dtype=int), offsets


def run(source, output):
    t, cpu = time.perf_counter(), time.process_time()
    train_rows, dev_rows = load(source, "train"), load(source, "dev")
    train, ta = select(train_rows)
    dev, da = select(dev_rows, {r["topic_id"] for r in train_rows},
                     {norm(r["initial_request"]) for r in train_rows}, one=True)
    assert train and dev
    models = fit_vectors(train)
    x, y, _ = features(train, models)
    z, _, offsets = features(dev, models)
    prior = np.zeros(len(z))
    preds = {"prior": prior, "request_lex": z[:, :2].mean(axis=1),
             "answer_lex": z[:, 10:12].mean(axis=1)}
    for name, stop in (("request_fit", 5), ("full_fit", x.shape[1])):
        clf = LogisticRegression(C=1, max_iter=1000, class_weight="balanced", random_state=0)
        clf.fit(x[:, :stop], y)
        preds[name] = clf.predict_proba(z[:, :stop])[:, 1]
    answer_counts = Counter((c["topic"], norm(c["answer"])) for c in dev)
    receipts = []
    for i, c in enumerate(dev):
        start, end = offsets[i:i+2]
        ids = [v[0] for v in c["catalog"]]
        row = {k: c[k] for k in ("topic", "question_id", "gold")}
        row["catalog"] = ids
        row["answer_digest"] = digest(norm(c["answer"]))
        row["duplicate_reply"] = answer_counts[c["topic"], norm(c["answer"])] > 1
        row["ranks"], row["ties"] = {}, {}
        for name, vals in preds.items():
            scores = vals[start:end]
            rank = sorted(range(len(ids)), key=lambda j: (-scores[j], ids[j]))
            row["ranks"][name] = [ids[j] for j in rank]
            row["ties"][name] = bool(sum(scores[j] == scores[rank[0]] for j in rank) > 1)
        receipts.append(row)
    stats = {}
    for name in preds:
        groups = defaultdict(list)
        for r in receipts:
            groups[r["topic"]].append(r["gold"] == r["ranks"][name][0])
        stats[name] = {
            "top1": sum(r["gold"] == r["ranks"][name][0] for r in receipts),
            "top2": sum(r["gold"] in r["ranks"][name][:2] for r in receipts),
            "ties": sum(r["ties"][name] for r in receipts),
            "duplicate_reply_top1": sum(r["duplicate_reply"] and r["gold"] == r["ranks"][name][0] for r in receipts),
            "topic_macro": float(np.mean([np.mean(v) for v in groups.values()])),
        }
    n = len(receipts)
    full = sum(len(r["catalog"])+1 for r in receipts) / n
    top2 = sum(min(2,len(r["catalog"]))+1 for r in receipts) / n
    # Independently recount using sets of candidate IDs and first-ranked pairs.
    gold = {(r["topic"], r["gold"]) for r in receipts}
    hits = {(r["topic"], r["gold"]) for r in receipts if r["ranks"]["full_fit"][0] == r["gold"]}
    independent = len(gold) == n and len(hits) == stats["full_fit"]["top1"]
    gates = {
        "cohort": da["eligible_topics"] >= 30 and n >= 100,
        "recount": independent,
        "request_gain": stats["full_fit"]["top1"]-stats["request_fit"]["top1"] >= .10*n,
        "lexical_gain": stats["full_fit"]["top1"]-stats["answer_lex"]["top1"] >= .05*n,
        "coverage_choices": stats["full_fit"]["top2"] >= .9*n and top2 <= .8*full,
    }
    payload = json.dumps(receipts, sort_keys=True, separators=(",", ":"))
    metrics = dict(train_replies=len(train), train_pairs=len(y), dev_replies=n,
                   train_audit=ta, dev_audit=da, stats=stats,
                   duplicate_replies=sum(r["duplicate_reply"] for r in receipts),
                   full_mean_options=full, top2_mean_options=top2, gates=gates,
                   receipt_digest=digest(payload), cpu_s=time.process_time()-cpu,
                   wall_s=time.perf_counter()-t, peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    output.mkdir(parents=True, exist_ok=True)
    (output/"receipts.json").write_text(json.dumps(receipts, indent=2)+"\n")
    (output/"metrics.json").write_text(json.dumps(metrics, indent=2)+"\n")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    run(a.source, a.out)
