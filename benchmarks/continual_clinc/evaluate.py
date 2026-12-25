"""Class-incremental learning across ten original CLINC150 domains."""
import argparse
import base64
from datetime import datetime,timezone
import gzip
import hashlib
import json
from pathlib import Path
import platform
import sys
import time
import numpy as np
import scipy
import sklearn
from sklearn.naive_bayes import MultinomialNB
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.sparse_nb import SparseNB,vectorizer
from benchmarks.clinc.evaluate import dataset,DATA_SHA,sha

DOMAIN_SHA="b947b579d3b8e74b06f93b01083d8efaff2888b43a3e362533bd88a6e1211b3a"

def baseline(rows):
    t=time.perf_counter()
    x=vectorizer().transform([r[0] for r in rows])
    model=MultinomialNB(alpha=1,fit_prior=False).fit(x,[r[1] for r in rows])
    return model,time.perf_counter()-t

def metrics(pred,gold,current):
    old=np.array([label not in current for label in gold])
    correct=pred==gold
    return {"seen_n":len(gold),"seen_correct":int(correct.sum()),
            "prior_n":int(old.sum()),"prior_correct":int((correct&old).sum()),
            "current_n":int((~old).sum()),"current_correct":int((correct&~old).sum())}

def compress(x):
    return gzip.compress(json.dumps(x,separators=(",",":"),ensure_ascii=True).encode(),mtime=0)

def run(data,domains,out):
    global_labels=sorted({r[1] for r in data["train"]})
    assert len(global_labels)==150 and len(domains)==10 and len(set().union(*(set(v) for v in domains.values())))==150
    assert set(global_labels)==set().union(*(set(v) for v in domains.values()))
    ids={l:i for i,l in enumerate(global_labels)}
    order=sorted(domains)
    train=data["train"];test=data["test"]
    per_label={l:[] for l in global_labels}
    for row in train:per_label[row[1]].append(row)
    assert all(len(v)==100 for v in per_label.values())
    all_x=vectorizer().transform([r[0] for r in test])
    results=[]
    for schedule,domain_order in [("ascending",order),("descending",list(reversed(order)))]:
        candidate=SparseNB();seen=[];seen_labels=set();stored=[];sizes=[]
        for stage,domain in enumerate(domain_order,1):
            current=set(domains[domain]);batch=[r for r in train if r[1] in current]
            assert len(batch)==1500 and not current&seen_labels
            start=time.perf_counter();candidate.update([r[0] for r in batch],[r[1] for r in batch]);learn_time=time.perf_counter()-start
            checkpoint=candidate.checkpoint()
            # Reopen just the compact sufficient statistics before evaluation/next stage.
            candidate=SparseNB.from_checkpoint(checkpoint)
            assert checkpoint==candidate.checkpoint()
            seen.extend(batch);seen_labels.update(current)
            # Fully replayed reference on same hashed features; separate scikit implementation.
            full,full_time=baseline(seen)
            recent,recent_time=baseline(batch)
            rehearsal=[r for r in stored]+batch
            limited,limited_time=baseline(rehearsal)
            # keep first 10 original-order examples per previously observed label
            stored.extend(r for l in sorted(current) for r in per_label[l][:10])
            idx=[i for i,row in enumerate(test) if row[1] in seen_labels]
            x=all_x[idx];gold=np.array([test[i][1] for i in idx])
            start=time.perf_counter();scores=candidate.score(x);candidate_time=time.perf_counter()-start
            reference=full.predict_joint_log_proba(x)
            assert candidate.labels==full.classes_.tolist()
            score_error=float(np.max(np.abs(scores-reference)))
            assert np.allclose(scores,reference,rtol=0,atol=1e-8)
            assert np.array_equal(candidate.docs,full.class_count_)
            assert np.array_equal(candidate.counts.toarray(),full.feature_count_)
            cand_idx=np.argmax(scores,axis=1);ref_idx=np.argmax(reference,axis=1)
            pred={"stats":np.array(candidate.labels)[cand_idx],"replay":full.classes_[ref_idx],
                  "recent_only":recent.predict(x),"limited_rehearsal":limited.predict(x)}
            disagreements=cand_idx!=ref_idx
            ties=int(disagreements.sum())
            if ties:
                assert np.all(np.max(reference[disagreements],axis=1)-reference[disagreements,cand_idx[disagreements]]<=1e-8)
            row={"schedule":schedule,"stage":stage,"domain":domain,"labels":len(seen_labels),
                 "batch_rows":len(batch),"replay_training_rows":len(seen),"limited_training_rows":len(rehearsal),
                 "stats_update_seconds":learn_time,"replay_fit_seconds":full_time,
                 "recent_fit_seconds":recent_time,"limited_fit_seconds":limited_time,
                 "stats_score_seconds":candidate_time,
                 "checkpoint_bytes":len(checkpoint),"replay_raw_gzip_bytes":len(compress(seen)),
                 "limited_raw_gzip_bytes":len(compress(stored)),"nonzero_counts":int(candidate.counts.nnz),
                 "count_agreement":True,"max_score_error":score_error,
                 "prediction_tie_disagreements":ties,"metrics":{m:metrics(p,gold,current) for m,p in pred.items()}}
            results.append(row)
            # Indices, gold and predicted label indices; no redistributed original utterances.
            packed=[idx,[ids[v] for v in gold],{m:[ids[v] for v in p] for m,p in pred.items()}]
            (out/f"{schedule}-{stage:02}.json").write_text(json.dumps({**row,"predictions_codec":"gzip+base64 json [test_indices,gold_label_indices,{method:predicted_indices}]","predictions":base64.b64encode(compress(packed)).decode()},indent=2)+"\n")
        assert len(candidate.labels)==150
        (out/f"{schedule}-final-checkpoint.sha256").write_text(hashlib.sha256(candidate.checkpoint()).hexdigest()+"\n")
    (out/"labels.json").write_text(json.dumps(global_labels)+"\n")
    return results

def main():
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--domains",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    if sha(a.domains)!=DOMAIN_SHA:raise ValueError("domain hash mismatch")
    d=dataset(a.data);domains=json.loads(a.domains.read_text())
    if (a.out/"report.json").exists():raise ValueError("fresh output directory")
    a.out.mkdir(parents=True,exist_ok=True)
    start=datetime.now(timezone.utc).isoformat()
    rows=run(d,domains,a.out)
    final={}
    for s in ("ascending","descending"):
        sub=[r for r in rows if r["schedule"]==s];last=sub[-1]
        final[s]={"stages":len(sub),"stats_fit_rows":sum(r["batch_rows"] for r in sub),
                  "replay_fit_rows":sum(r["replay_training_rows"] for r in sub),
                  "limited_fit_rows":sum(r["limited_training_rows"] for r in sub),
                  "stats_update_seconds":sum(r["stats_update_seconds"] for r in sub),
                  "replay_fit_seconds":sum(r["replay_fit_seconds"] for r in sub),
                  "checkpoint_bytes":last["checkpoint_bytes"],"raw_replay_bytes":last["replay_raw_gzip_bytes"],
                  "limited_raw_bytes":last["limited_raw_gzip_bytes"],
                  "max_score_error":max(r["max_score_error"] for r in sub),"prediction_tie_disagreements":sum(r["prediction_tie_disagreements"] for r in sub),
                  "total_seen_predictions":sum(r["metrics"]["stats"]["seen_n"] for r in sub),
                  "final_metrics":last["metrics"]}
    files=["src/sparse_nb.py","benchmarks/continual_clinc/evaluate.py","benchmarks/clinc/evaluate.py"]
    report={"started_at":start,"completed_at":datetime.now(timezone.utc).isoformat(),"dataset_sha256":DATA_SHA,"domains_sha256":DOMAIN_SHA,
            "hashes":{p:sha(ROOT/p) for p in files},"environment":{"python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__,"sklearn":sklearn.__version__},
            "metrics":final,"stages":rows,"model":"sparse multinomial Naive Bayes learning sufficient statistics; sklearn batch NB reference",
            "split":"reused_external_fixed_test","wall_power_w":None,"total_energy_j":None}
    (a.out/"report.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(final,indent=2))
if __name__=="__main__":main()
