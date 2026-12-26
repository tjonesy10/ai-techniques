"""Rank publisher-available tool schemas; never execute a tool or query."""
import argparse,hashlib,json,pathlib,re,resource,time
import numpy as np
import onnxruntime as ort
from sklearn.feature_extraction.text import TfidfVectorizer
from tokenizers import Tokenizer

def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def trunc(s):return " ".join(s.split()[:140])
def name_text(s):return re.sub(r"[^\w]+|_"," ",re.sub(r"([a-z0-9])([A-Z])",r"\1 \2",s))
def selected(assets):
    a={r["id"]:r["ground_truth"] for r in load(assets/"answers.json")}
    rows=[];counts={}
    for cohort,filename in [("relevant","multiple.json"),("irrelevant","irrelevance.json")]:
        eligible=[];raw=load(assets/filename)
        for r in raw:
            functions=r["function"];q=r["question"]
            if len(q)!=1 or len(q[0])!=1 or q[0][0].get("role")!="user" or not isinstance(q[0][0].get("content"),str):continue
            if len(functions)<(2 if cohort=="relevant" else 1):continue
            if any(not isinstance(f.get("name"),str) or not f["name"] or not isinstance(f.get("description"),str) or not isinstance(f.get("parameters"),dict) for f in functions):continue
            names=[f["name"] for f in functions]
            if len(names)!=len(set(names)):continue
            target=None
            if cohort=="relevant":
                answer=a.get(r["id"],[])
                if len(answer)!=1 or len(answer[0])!=1:continue
                target=next(iter(answer[0]))
                if target not in names:continue
            docs=[]
            for f in functions:
                props=f["parameters"].get("properties",{})
                if not isinstance(props,dict):props={}
                desc=[name_text(k)+" "+str(v.get("description","") if isinstance(v,dict) else "") for k,v in props.items()]
                docs.append(trunc(" ".join([name_text(f["name"]),f["description"],*desc])))
            eligible.append(dict(id=r["id"],question=trunc(q[0][0]["content"]),names=names,docs=docs,target=target,cohort=cohort))
        assert len({r["id"] for r in eligible})==len(eligible)
        eligible.sort(key=lambda r:sha(("X136:"+r["id"]).encode()))
        assert len(eligible)>=384
        for i,r in enumerate(eligible[:384]):
            r["split"]="calibration" if i<128 else "test";rows.append(r)
        counts[cohort]={"raw":len(raw),"eligible":len(eligible),"excluded":len(raw)-len(eligible)}
    return rows,counts

def fit_lex(docs,queries,locations):
    scores=np.zeros(len(docs),dtype=np.float64);timing={}
    t=time.perf_counter()
    for label,kwargs in (("word",dict(ngram_range=(1,2),token_pattern=r"(?u)\b\w+\b")),("char",dict(analyzer="char",ngram_range=(3,5)))):
        v=TfidfVectorizer(dtype=np.float32,**kwargs)
        x=v.fit_transform(docs);y=v.transform(queries)
        for i,(a,b) in enumerate(locations):
            scores[a:b]+=.5*(x[a:b] @ y[i].T).toarray().ravel()
        timing[label]={"features":len(v.vocabulary_),"sparse_bytes":x.data.nbytes+x.indices.nbytes+x.indptr.nbytes+y.data.nbytes+y.indices.nbytes+y.indptr.nbytes}
    timing["elapsed_s"]=time.perf_counter()-t
    return scores,timing

def dense(assets,docs,queries,locations):
    start=time.perf_counter()
    tokenizer=Tokenizer.from_file(str(assets/"mini-tokenizer.json"));tokenizer.enable_padding();tokenizer.enable_truncation(max_length=256)
    opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1
    sess=ort.InferenceSession(str(assets/"mini.onnx"),sess_options=opts,providers=["CPUExecutionProvider"])
    def enc(strings):
        out=[];truncs=0
        for j in range(0,len(strings),16):
            e=tokenizer.encode_batch(strings[j:j+16]);truncs+=sum(bool(x.overflowing) for x in e)
            attr={"input_ids":"ids","attention_mask":"attention_mask","token_type_ids":"type_ids"}
            inp={i.name:np.array([getattr(x,attr[i.name]) for x in e],np.int64) for i in sess.get_inputs()}
            mask=inp["attention_mask"][:,:,None].astype(np.float32)
            h=sess.run([sess.get_outputs()[0].name],inp)[0]
            z=(h*mask).sum(1)/mask.sum(1);z/=np.maximum(np.linalg.norm(z,axis=1,keepdims=True),1e-12)
            out.append(z)
        return np.concatenate(out),truncs
    setup=time.perf_counter()-start;t=time.perf_counter();x,dt=enc(docs);build=time.perf_counter()-t
    t=time.perf_counter();y,qt=enc(queries);query=time.perf_counter()-t
    scores=np.empty(len(docs),np.float64);t=time.perf_counter()
    for i,(a,b) in enumerate(locations):scores[a:b]=(x[a:b]@y[i])
    return scores,dict(setup_s=setup,build_s=build,query_s=query,score_s=time.perf_counter()-t,doc_truncated=dt,query_truncated=qt,vector_bytes=x.nbytes+y.nbytes,model_bytes=(assets/"mini.onnx").stat().st_size)

def evaluation(items,threshold):
    yes=[r for r in items if r["target"] is not None];no=[r for r in items if r["target"] is None]
    correct=sum(r["top"][0]==r["target"] for r in yes);top3=sum(r["target"] in r["top"][:3] for r in yes)
    acc=[r for r in items if threshold is not None and r["score"]>=threshold]
    good=sum(r["target"] is not None and r["top"][0]==r["target"] for r in acc)
    bad=len(acc)-good;false=sum(r["target"] is None for r in acc)
    return dict(relevant=len(yes),irrelevant=len(no),top1=correct,top3=top3,accepted=len(acc),correct_accepted=good,wrong_accepted=bad,correct_held=correct-good,irrelevant_accepted=false,precision=good/len(acc) if acc else None,irrelevant_rejection=1-false/len(no),relevant_correct_coverage=good/len(yes))
def choose(cal):
    feasible=[]
    for t in sorted({r["score"] for r in cal}):
        m=evaluation(cal,t)
        if m["accepted"]>=25 and m["precision"]>=.9 and m["irrelevant_rejection"]>=.9:
            feasible.append((m["correct_accepted"],m["precision"],t))
    return max(feasible)[2] if feasible else None

def main(assets,out,manifest):
    t=time.perf_counter()
    for n,r in json.loads(manifest.read_text()).items():assert sha((assets/n).read_bytes())==r["sha256"],n
    rows,counts=selected(assets);docs=[];loc=[]
    for row in rows:
        a=len(docs);docs.extend(row["docs"]);loc.append((a,len(docs)))
    queries=[r["question"] for r in rows];prep=time.perf_counter()-t
    lex,lt=fit_lex(docs,queries,loc);mini,mt=dense(assets,docs,queries,loc)
    assert np.isfinite(lex).all() and np.isfinite(mini).all()
    both=(lex+mini)/2;flat={"lexical":lex,"mini":mini,"hybrid":both}
    score_rows=[dict(id=r["id"],names=r["names"],scores={k:v[a:b].tolist() for k,v in flat.items()}) for r,(a,b) in zip(rows,loc)]
    raw=json.dumps(score_rows,sort_keys=True,separators=(",",":")).encode()+b"\n"
    result=dict(counts=counts,scores_sha256=sha(raw),methods={},schema_positions=len(docs))
    names_cal={f for r in rows if r["split"]=="calibration" for f in r["names"]};names_test={f for r in rows if r["split"]=="test" for f in r["names"]}
    result["tool_name_overlap"]=[len(names_cal),len(names_test),len(names_cal&names_test)]
    for k,v in flat.items():
        ranked=[]
        for r,(a,b) in zip(rows,loc):
            order=np.argsort(-v[a:b],kind="stable");top=[r["names"][i] for i in order]
            ranked.append(dict(id=r["id"],split=r["split"],target=r["target"],top=top,score=float(v[a:b][order[0]])))
        cal=[x for x in ranked if x["split"]=="calibration"];test=[x for x in ranked if x["split"]=="test"]
        threshold=choose(cal);result["methods"][k]=dict(threshold=threshold,calibration=evaluation(cal,threshold),test=evaluation(test,threshold),ranked=ranked)
    out.mkdir(parents=True,exist_ok=True);(out/"scores.json").write_bytes(raw)
    (out/"receipt.json").write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")
    (out/"timing.json").write_text(json.dumps(dict(prep_s=prep,lexical=lt,mini=mt,wall_s=time.perf_counter()-t,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2)+"\n")
    print(json.dumps({k:{i:v for i,v in m.items() if i!="ranked"} for k,m in result["methods"].items()},indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("assets",type=pathlib.Path);p.add_argument("out",type=pathlib.Path);p.add_argument("manifest",type=pathlib.Path);a=p.parse_args();main(a.assets,a.out,a.manifest)
