"""Pinned small extractive ONNX reader with held-out span and answerability audits."""
import argparse,base64,collections,hashlib,json,math,resource,time,zlib
from pathlib import Path
from tools.x345_span_evidence import fixture,norm,labels,digest,cut,metrics
ROOT=Path(__file__).resolve().parents[1]
SALT="x347-quac-v1:"
MODEL={"onnx/model_int8.onnx":"4db70e7a019e32bf652fb9d30a5c24d18b6949fae2f1dd00d9fe6d43052b77cd","tokenizer.json":"7b62d797c95d1563d3467f48daad0eca3e150f2d587e7e687b557c9ef1b25473","config.json":"c2321a2d8d4945ef0f26abfbb4aa9dded2a7ce14aa35bb8daa2eb94765629538"}
QUAC="09e622916280ba04c9352acb1bc5bbe80f11a2598f6f34e934c51d9e6570f378"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def encode(tok,q,c):
    e=tok.encode(q,c)
    assert len(e.ids)<=512 and e.ids[0]==0 and e.sequence_ids[0] is None
    return e
def choose_transfer(path,tok,prior_titles):
    assert sha(path)==QUAC
    pool={True:[],False:[]}
    for a in json.loads(path.read_text())["data"]:
        title=a["title"]
        if norm(title.replace("_"," ")) in prior_titles:continue
        for p in a["paragraphs"]:
            c=p["context"];q=p["qas"][0];aa=q["answers"]+[q["orig_answer"]]
            if not c.endswith(" CANNOTANSWER"):continue
            if not all(c[x["answer_start"]:x["answer_start"]+len(x["text"])]==x["text"] for x in aa):continue
            flags={x["text"]!="CANNOTANSWER" for x in aa}
            if len(flags)!=1:continue
            c=c[:-len(" CANNOTANSWER")];answerable=flags.pop()
            g={norm(x["text"]) for x in aa} if answerable else set()
            if "" in g or (answerable and not all(x["answer_start"]+len(x["text"])<=len(c) for x in aa)):continue
            if len(tok.encode(q["question"],c).ids)>512:continue
            pool[answerable].append(dict(split="transfer",qid=q["id"],title=title,source=digest(c),ctx=c,question=q["question"],gold=g))
    taken=set();out=[]
    # Scarcer negative stratum first, disjoint pages in both strata.
    for answerable in (False,True):
        selected=[]
        for r in sorted(pool[answerable],key=lambda r:digest(SALT+r["qid"])):
            title=norm(r["title"].replace("_"," "))
            if title in taken:continue
            taken.add(title);selected.append(r)
            if len(selected)==32:break
        assert len(selected)==32,(answerable,len(selected),len(pool[answerable]))
        out+=selected
    return out,{str(k):len(v) for k,v in pool.items()}
def cases(src,quac,tok):
    p=fixture(src);titles={norm(v["title"].replace("_"," ")) for ps in p.values() for v in ps}
    rows=[dict(split=s,qid=q["id"],title=p["title"],source=p["key"],ctx=p["ctx"],question=q["question"],gold=labels(p["ctx"],q)) for s,ps in p.items() if s!="train" for p in ps for q in p["qs"]]
    tr,pool=choose_transfer(quac,tok,titles);rows+=tr
    assert len(rows)==512 and len({r["qid"] for r in rows})==512
    for r in rows:encode(tok,r["question"],r["ctx"])
    return rows,pool
def manifest(cases,tok):
    return [dict(split=r["split"],qid=r["qid"],source=r["source"],title_sha=digest(r["title"]),answerable=bool(r["gold"]),tokens=len(encode(tok,r["question"],r["ctx"]).ids)) for r in cases]
def f1(a,b):
    x,y=norm(a).split(),norm(b).split()
    if not x or not y:return float(x==y)
    n=sum((collections.Counter(x)&collections.Counter(y)).values())
    return 2*n/(len(x)+len(y)) if n else 0.
def span(e,start,end,c):
    n=len(e.ids);assert len(start)==len(end)==n and all(math.isfinite(float(v)) for v in [*start,*end])
    seq=e.sequence_ids
    candidates=[]
    for i in range(n):
        if seq[i]!=1:continue
        for j in range(i,min(i+30,n)):
            if seq[j]!=1:break
            a,b=e.offsets[i][0],e.offsets[j][1]
            while a<b and c[a].isspace():a+=1
            while a<b and c[b-1].isspace():b-=1
            if a<b:candidates.append((float(start[i])+float(end[j]),i,j,a,b))
    assert candidates
    score,i,j,a,b=max(candidates,key=lambda x:(x[0],-x[1],-x[2]))
    null=float(start[0])+float(end[0])
    return a,b,i,j,score,null
def packed(start,end):
    import numpy as np
    return base64.b64encode(zlib.compress(np.asarray([start,end],dtype="<f4").tobytes(),9)).decode()
def unpack(v,n):
    import numpy as np
    raw=zlib.decompress(base64.b64decode(v));assert len(raw)==8*n
    return np.frombuffer(raw,dtype="<f4").reshape(2,n)
def score_row(r,tok,start,end):
    e=encode(tok,r["question"],r["ctx"]);a,b,i,j,s,null=span(e,start,end,r["ctx"])
    pred=r["ctx"][a:b];g=r["gold"]
    return dict(split=r["split"],qid=r["qid"],source=r["source"],answerable=bool(g),tokens=len(e.ids),start=a,end=b,start_token=i,end_token=j,span_sha256=digest(pred),score=s-null,span_logit=s,null_logit=null,exact=norm(pred) in g,f1=max((f1(pred,x) for x in g),default=0.0))
def summaries(rows):
    cal=[r for r in rows if r["split"]=="cal"];threshold=cut(cal)
    results={}
    for s in ("cal","held","transfer"):
        part=[r for r in rows if r["split"]==s]
        result=dict(n=len(part),answerable=sum(r["answerable"] for r in part),answerable_mean_f1=sum(r["f1"] for r in part)/sum(r["answerable"] for r in part))
        for name,t in (("always",-float("inf")),("native",0.),("calibrated",threshold)):
            m=metrics(part,t)
            accepted=[r for r in part if t is not None and r["score"]>=t]
            m["selective_f1"]=sum(r["f1"] for r in accepted)/len(accepted) if accepted else None
            result[name]=m
        results[s]=result
    held=results["held"];transfer=results["transfer"];h=held["calibrated"];t=transfer["calibrated"]
    gates=dict(matched_span_gain=held["always"]["correct"]>=32,held_precision=h["precision"] is not None and h["precision"]>=.8,held_coverage=h["correct"]>=32,held_impossible=h["impossible_accepted"]<=6,transfer_precision=t["precision"] is not None and t["precision"]>=.8,transfer_coverage=t["correct"]>=8,transfer_impossible=t["impossible_accepted"]<=2)
    return dict(threshold=threshold,results=results,gates=gates)
def audit(cs,tok,rows,report):
    by={r["qid"]:r for r in cs};assert len(rows)==len(by) and len({r["qid"] for r in rows})==len(by)
    for r in rows:
        c=by[r["qid"]];e=encode(tok,c["question"],c["ctx"]);start,end=unpack(r["logits"],len(e.ids))
        d=score_row(c,tok,start,end)
        assert all(r[k]==v for k,v in d.items()),r["qid"]
        assert r["infer_cpu_s"]>=0 and r["stage_cpu_s"]>=r["infer_cpu_s"]
    assert all(report[k]==v for k,v in summaries(rows).items())
    return dict(verified_rows=len(rows),verified_logits=sum(2*r["tokens"] for r in rows),verified_thresholds=1,source_offsets_verified=len(rows))
def main():
    import numpy as np
    from tokenizers import Tokenizer
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--quac",type=Path,required=True);p.add_argument("--model",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--prepare-only",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    for f,h in MODEL.items():assert sha(a.model/f)==h,f
    tok=Tokenizer.from_file(str(a.model/"tokenizer.json"))
    cs,pool=cases(a.source,a.quac,tok);m=manifest(cs,tok)
    a.output.mkdir(parents=True,exist_ok=True)
    if a.prepare_only:
        (a.output/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(pool);return
    assert m==json.loads((ROOT/"runs/X347-heldout-001/manifest.json").read_text())
    if a.audit:
        rows=[json.loads(l) for l in (a.output/"rows.jsonl").read_text().splitlines()]
        report=json.loads((a.output/"report.json").read_text())
        v=audit(cs,tok,rows,report);(a.output/"audit.json").write_text(json.dumps(v,indent=2)+"\n");print(v);return
    import onnxruntime as ort
    opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
    w=time.monotonic();cpu=time.process_time();sess=ort.InferenceSession(str(a.model/"onnx/model_int8.onnx"),sess_options=opts,providers=["CPUExecutionProvider"])
    setup=dict(wall_s=time.monotonic()-w,cpu_s=time.process_time()-cpu)
    rows=[];wall=time.monotonic()
    for r in cs:
        stage=time.process_time();e=encode(tok,r["question"],r["ctx"])
        inp={"input_ids":np.asarray([e.ids],dtype=np.int64),"attention_mask":np.asarray([e.attention_mask],dtype=np.int64)}
        tick=time.process_time();start,end=sess.run(["start_logits","end_logits"],inp);infer=time.process_time()-tick
        d=score_row(r,tok,start[0],end[0]);d.update(infer_cpu_s=infer,stage_cpu_s=time.process_time()-stage,logits=packed(start[0],end[0]));rows.append(d)
        if len(rows)%64==0:print(f"{len(rows)}/{len(cs)}",flush=True)
    report={**summaries(rows),"setup":setup,"wall_s":time.monotonic()-wall,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"model_bytes":(a.model/"onnx/model_int8.onnx").stat().st_size,"candidate_pool":pool,"timing":{s:{k:sum(r[k] for r in rows if r["split"]==s) for k in ("infer_cpu_s","stage_cpu_s")} for s in ("cal","held","transfer")}}
    audit(cs,tok,rows,report)
    (a.output/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows));(a.output/"report.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2))
if __name__=="__main__":main()
