"""Predict a typed predicate COUNT signature, not a SPARQL query."""
import collections
import hashlib
import json
import random
import resource
import sys
import time
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import Ridge
from sklearn.preprocessing import normalize


def signature(query):
    lines = query.splitlines()
    bag = collections.Counter({"@count" if "count(*)" in lines[0] else "@select": 1})
    for line in lines[1:-1]:
        if line.startswith("FILTER"):
            bag["@filter"] += 1
            continue
        tokens = line.rstrip(" .").split()
        if len(tokens) != 3:
            raise ValueError(line)
        _, pred, obj = tokens
        bag["a:" + obj if pred == "a" else pred] += 1
    return dict(bag)


def indices(n, count, seed):
    return sorted(random.Random(seed).sample(range(n), count))


def main(train, test, output):
    start = time.process_time()
    tr = pq.read_table(train).to_pylist()
    te = pq.read_table(test).to_pylist()
    training = indices(len(tr), 12000, 387)
    testing = indices(len(te), 1000, 1387)
    words = [tr[i]["question"] for i in training]
    train_q = set(words)
    rows = [i for i in testing if te[i]["question"] not in train_q]
    bags = [signature(tr[i]["query"]) for i in training]
    labels = sorted({k for b in bags for k in b})
    cols = {k: i for i, k in enumerate(labels)}
    y = np.zeros((len(bags), len(labels)), dtype=np.float32)
    for i, b in enumerate(bags):
        for key, val in b.items():
            y[i, cols[key]] = val
    vector = CountVectorizer(ngram_range=(1, 3), token_pattern=r"(?u)\b\w+\b|[^\w\s]", min_df=2, dtype=np.float32)
    X = vector.fit_transform(words)
    Q = vector.transform([te[i]["question"] for i in rows])
    common = time.process_time() - start
    t = time.process_time()
    xn, qn = normalize(X), normalize(Q)
    nearest = []
    for a in range(0, len(rows), 64):
        similarities = (qn[a:a+64] @ xn.T).toarray()
        nearest.extend(similarities.argmax(axis=1).tolist())
    near_cpu = time.process_time() - t
    t = time.process_time()
    model = Ridge(alpha=10.0, solver="lsqr", tol=0.001, max_iter=300).fit(X, y)
    predictions = np.maximum(0, np.rint(model.predict(Q))).astype(int)
    ridge_cpu = time.process_time() - t
    receipts = []
    for j, idx in enumerate(rows):
        preds = {label: int(v) for label, v in zip(labels, predictions[j]) if v}
        receipts.append({"row": idx, "neighbor": training[nearest[j]], "nearest": bags[nearest[j]], "factorized": preds})
    info = {"train_rows":len(training),"test_sample":len(testing),"eligible":len(rows),"excluded": sorted(set(testing)-set(rows)),
            "labels":len(labels),"features":X.shape[1],"common_cpu":common,
            "cpu":{"nearest":common+near_cpu,"factorized":common+ridge_cpu},
            "ridge_coeff_bytes":model.coef_.nbytes+model.intercept_.nbytes,
            "nearest_sparse_bytes":xn.data.nbytes+xn.indices.nbytes+xn.indptr.nbytes,
            "rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"receipts":receipts}
    Path(output).write_text(json.dumps(info,sort_keys=True))
    print({k:v for k,v in info.items() if k!="receipts"})


if __name__ == "__main__":
    main(*sys.argv[1:])
