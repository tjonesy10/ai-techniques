import argparse,gzip,hashlib,json,sys,time
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import numpy as np
import scipy,sklearn
from sklearn.naive_bayes import MultinomialNB
from src.reversible_nb import ReversibleNB
from src.sparse_nb import vectorizer

def now():return datetime.now(timezone.utc).isoformat()
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def packed(obj):return gzip.compress(json.dumps(obj,separators=(",",":")).encode(),mtime=0)
def main(data,out):
    start=now()
    sha=digest(data)
    assert sha=="36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0"
    dataset=json.loads(Path(data).read_text());train=dataset["train"];test=dataset["test"]
    vocab=sorted({l for _,l in train});nextlabel={v:vocab[(i+1)%len(vocab)] for i,v in enumerate(vocab)}
    raw=dict(enumerate([list(x) for x in train]))
    corrupted=list(range(0,len(train),100))
    for i in corrupted:raw[i][1]=nextlabel[raw[i][1]]
    tic=time.perf_counter();candidate=ReversibleNB([x for x,l in raw.values()],[l for x,l in raw.values()],"train")
    initial_seconds=time.perf_counter()-tic
    xt=vectorizer().transform([t for t,l in test]);gold=np.array([l for t,l in test])
    stale=np.array(vocab)[np.argmax(candidate.model.score(xt),axis=1)]
    stages=[];edits=[];applied=0
    def snap(name,seconds):
        tic=time.perf_counter();ref=MultinomialNB(alpha=1,fit_prior=False).fit(vectorizer().transform([x for x,l in raw.values()]),[l for x,l in raw.values()])
        replay_seconds=time.perf_counter()-tic
        assert list(ref.classes_)==candidate.model.labels
        assert np.array_equal(ref.class_count_,candidate.model.docs)
        assert np.array_equal(ref.feature_count_,candidate.model.counts.toarray())
        a=candidate.model.score(xt);b=xt@ref.feature_log_prob_.T+ref.class_log_prior_
        err=float(np.max(np.abs(a-b)));assert err<1e-8
        pa=np.argmax(a,axis=1);pb=np.argmax(b,axis=1)
        diff=np.flatnonzero(pa!=pb)
        assert all(b[i,pb[i]]-b[i,pa[i]]<1e-8 for i in diff)
        stages.append({"stage":name,"active_rows":len(raw),"applied_total":applied,
          "max_score_error":err,"prediction_disagreements":len(diff),"correct":int(np.sum(np.array(vocab)[pa]==gold)),
          "stale_correct":int(np.sum(stale==gold)),"candidate_checkpoint_bytes":len(candidate.checkpoint()),
          "raw_active_gzip_bytes":len(packed(list(raw.items()))),"candidate_seconds":seconds,"replay_fit_seconds":replay_seconds,
          "prediction_sha256":hashlib.sha256(bytes(pa)).hexdigest()})
    def edit(i,label,kind):
        nonlocal applied
        v=candidate.observations[str(i)][1];op=f"{kind}-{i}"
        req=[op,"train",str(i),v,label];assert candidate.apply(*req)=="applied"
        edits.append(req);applied+=1
        if label is None:del raw[i]
        else:raw[i][1]=label
    snap("corrupted_initial",initial_seconds)
    tic=time.perf_counter()
    for i in corrupted:edit(i,train[i][1],"restore")
    snap("restored_labels",time.perf_counter()-tic)
    tic=time.perf_counter()
    for i in range(1,len(train),97):edit(i,None,"withdraw")
    snap("withdrawn",time.perf_counter()-tic)
    tic=time.perf_counter()
    for i in range(2,len(train),113):
        if i in raw:edit(i,nextlabel[raw[i][1]],"revise")
    snap("artificial_revision",time.perf_counter()-tic)
    prev=candidate.checkpoint();controls={}
    tic=time.perf_counter()
    for req in edits:assert candidate.apply(*req)=="retry"
    controls["retries"]=len(edits)
    bad=[["restore-0","train","0",0,None],["new-stale","train","0",0,None],
         ["new-scope","other","0",1,None],["new-unknown","train","missing",0,None],
         ["new-retracted","train","1",1,vocab[0]]]
    for req in bad:
        try:candidate.apply(*req)
        except ValueError:controls[req[0]]="rejected"
        else:raise AssertionError(req)
    assert candidate.checkpoint()==prev
    snap("after_controls",time.perf_counter()-tic)
    report={"started_at":start,"completed_at":now(),"dataset_sha256":sha,"stages":stages,"controls":controls,
          "initial_vectorized_rows":len(train),"total_applied_edits":applied,"replay_rows":sum(s["active_rows"] for s in stages),
          "power_w":None,"versions":{"python":sys.version.split()[0],"numpy":np.__version__,"scipy":scipy.__version__,"sklearn":sklearn.__version__},
          "implementation_sha256":digest("src/reversible_nb.py"),"evaluator_sha256":digest(__file__)}
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",required=True);p.add_argument("--out",required=True);a=p.parse_args();main(a.data,a.out)
