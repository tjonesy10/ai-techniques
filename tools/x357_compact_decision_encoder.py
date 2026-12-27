"""Frozen compact bi-encoder forecasting with explicit posterior calibration."""
import argparse,base64,hashlib,json,math,resource,struct,sys,time
from pathlib import Path
from tools.x353_exact_query_value import source_verified,scalar_world,grouped,HIDDEN
from tools.x354_probability_forecast import aggregate,restricted_prob
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/"runs/X357-heldout-001"
BACKENDS=("verdict-small","e5-small")
OPTIONS=("passage: The eventual paper review decision is accept.","passage: The eventual paper review decision is reject.")
COHORTS=(("matched",35420261227,12),("fresh",35720261227,24),("calibration",35720261228,24))
TS=(.25,.5,1.,2.,4.);BS=(-2.,-1.,0.,1.,2.)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def js(x):return json.dumps(x,indent=2,sort_keys=True)+"\n"
def read(path):return [json.loads(l) for l in path.open()]
def prepare(source):
    source_verified(source);sys.path.insert(0,str(source/"src"))
    import numpy as np
    from probabilitybench.tasks.world import RichFiniteWorld
    w=RichFiniteWorld("paper_review",nuisance_count=0)
    state=scalar_world();tab=[grouped(state,h) for h in (HIDDEN[0],HIDDEN[2])]
    types=grouped(state,tuple(range(1,9)));prior=math.fsum(m*p for m,p in state.values())
    matches={(m["case_id"],m["regime"]):m for m in json.loads((ROOT/"runs/X354-heldout-001/manifest.json").read_text())["rows"]}
    manifest=[];ids=set()
    for cohort,seed,n in COHORTS:
        lo,hi=[w.generate_dataset(n,[w.core_keys[j] for j in h],np.random.default_rng(seed)) for h in (HIDDEN[0],HIDDEN[2])]
        for a,b in zip(lo,hi,strict=True):
            assert a.case_id==b.case_id and a.true_outcome==b.true_outcome and all(a.visible[k]==v for k,v in b.visible.items())
            assert a.case_id not in ids;ids.add(a.case_id)
            for j,(regime,case) in enumerate((("low",a),("high",b))):
                codes=[]
                for k in w.core_keys:
                    if k not in case.visible:codes.append(None);continue
                    v=case.visible[k];c=sum(v>=t for t in (2.5,3.5)) if k in ("evidence","clarity") else w.core_field_values[k].index(v)
                    assert c==w.core_code(k,v);codes.append(c)
                p=tab[j][tuple(codes)][1];tp=types[(codes[0],)+(None,)*8][1]
                assert abs(p-case.posterior["accept"])<1e-10
                memo="; ".join(k.replace("_"," ")+": "+(f"{v} out of 5" if k in ("evidence","clarity") else str(v)) for k,v in case.visible.items())
                text="query: Predict the eventual decision in a synthetic paper review. Some details may be unavailable. Memo: "+memo+"."
                if cohort=="matched":
                    m=matches[(case.case_id,regime)]
                    assert case.visible==m["visible"] and p==m["p"] and case.true_outcome==m["sampled"]
                manifest.append(dict(key=sha("x357:"+cohort+case.case_id+regime),case_id=case.case_id,cohort=cohort,regime=regime,text=text,prompt_sha256=sha(text),p=p,sampled=case.true_outcome,priors={"uniform":.5,"population":prior,"type_prior":tp}))
    assert len(manifest)==120 and len(ids)==60
    return {"options":[{"key":"option"+str(i),"text":v,"prompt_sha256":sha(v)} for i,v in enumerate(OPTIONS)],"memos":manifest}

def verify_model(workspace,b):
    path=workspace/b
    pin=json.loads((DEST/"model-manifest.json").read_text())[b]
    for name,v in pin["files"].items():
        x=path/name;assert x.stat().st_size==v["bytes"] and hashlib.sha256(x.read_bytes()).hexdigest()==v["sha256"]
    return path,pin
def pack(x):return base64.b64encode(struct.pack("<384f",*x)).decode()
def unpack(x):
    a=struct.unpack("<384f",base64.b64decode(x,validate=True));assert all(map(math.isfinite,a));return a
def cosine(a,b):
    return math.fsum(x*y for x,y in zip(a,b,strict=True))/math.sqrt(math.fsum(x*x for x in a)*math.fsum(y*y for y in b))
def sigmoid(x):return restricted_prob(x,0.)
def predict(delta,T,b):return sigmoid(delta/T+b)

def infer(source,workspace,out,b):
    m=prepare(source);assert m==json.loads((DEST/"prompt-manifest.json").read_text())
    import numpy as np,onnxruntime as ort
    from tokenizers import Tokenizer
    path,pin=verify_model(workspace,b)
    file=next(p for p in path.glob("onnx/*.onnx"))
    tick=time.process_time();wall=time.monotonic()
    tok=Tokenizer.from_file(str(path/"tokenizer.json"));tok.no_truncation();tok.no_padding()
    encs=[tok.encode(r["text"]) for r in m["options"]+m["memos"]]
    assert all(0<len(e.ids)<=512 for e in encs)
    opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1
    sess=ort.InferenceSession(str(file),opts,providers=["CPUExecutionProvider"])
    inputs={i.name for i in sess.get_inputs()}
    assert inputs<= {"input_ids","attention_mask","token_type_ids"} and "input_ids" in inputs
    setup={"cpu_s":time.process_time()-tick,"wall_s":time.monotonic()-wall}
    tick=time.process_time();wall=time.monotonic()
    outputs=[]
    with (out/(b+".embeddings.jsonl")).open("w") as f:
        for r,e in zip(m["options"]+m["memos"],encs,strict=True):
            c=time.process_time();t=time.monotonic()
            ins={"input_ids":e.ids,"attention_mask":e.attention_mask,"token_type_ids":e.type_ids}
            arrays={k:np.asarray([ins[k]],dtype=np.int64) for k in inputs}
            vv=sess.run(None,arrays)
            layer=next(v for v in vv if v.ndim==3 and v.shape[-1]==384)
            mask=np.asarray(e.attention_mask,dtype=np.float64)
            pool=(layer[0].astype(np.float64)*mask[:,None]).sum(axis=0)/mask.sum()
            vec=(pool/np.linalg.norm(pool)).astype(np.float32);assert np.all(np.isfinite(vec))
            row=dict(key=r["key"],prompt_sha256=r["prompt_sha256"],tokens=len(e.ids),embedding=pack(vec),cpu_s=time.process_time()-c,wall_s=time.monotonic()-t)
            f.write(json.dumps(row,sort_keys=True)+"\n");f.flush();outputs.append(row)
    receipt={"exit":0,"rows":len(outputs),"setup":setup,"cpu_s":time.process_time()-tick,"wall_s":time.monotonic()-wall,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"weight_bytes":file.stat().st_size,"runtime_version":ort.__version__}
    (out/(b+".receipt.json")).write_text(js(receipt))

def fit_grid(rows):
    def mse(T,b):return math.fsum((predict(r["delta"],T,b)-r["p"])**2 for r in rows)/len(rows)
    T,b=min(((T,b) for T in TS for b in BS),key=lambda t:(mse(*t),*t))
    return {"temperature":T,"bias":b,"fit_mse":mse(T,b),"n":len(rows)}
def metrics(rows,k):
    return aggregate([(r["p"],r[k],r["sampled"]) for r in rows])
def score(source,out,audit=False):
    m=prepare(source);assert m==json.loads((DEST/"prompt-manifest.json").read_text())
    allrows=[];report={}
    for b in BACKENDS:
        raw=read(out/(b+".embeddings.jsonl"));receipt=json.loads((out/(b+".receipt.json")).read_text())
        assert len(raw)==122 and receipt["rows"]==122 and receipt["exit"]==0
        expected=m["options"]+m["memos"]
        for r,d in zip(raw,expected,strict=True):
            assert r["key"]==d["key"] and r["prompt_sha256"]==d["prompt_sha256"] and 0<r["tokens"]<=512
            v=unpack(r["embedding"]);assert abs(math.fsum(x*x for x in v)-1)<1e-5
        v0,v1=(unpack(r["embedding"]) for r in raw[:2])
        rows=[]
        for r,d in zip(raw[2:],m["memos"],strict=True):
            v=unpack(r["embedding"])
            z=[20*cosine(v,x) for x in (v0,v1)]
            rows.append(dict(**d,backend=b,logits=z,delta=z[0]-z[1],raw=restricted_prob(*z),cpu_s=r["cpu_s"],tokens=r["tokens"]))
        fit=fit_grid([r for r in rows if r["cohort"]=="calibration"])
        for r in rows:
            r["calibrated"]=predict(r["delta"],fit["temperature"],fit["bias"])
            r.update(r["priors"]);r["oracle"]=r["p"]
        result={}
        for cohort,_,_ in COHORTS:
            result[cohort]={}
            for regime in ("low","high","pooled"):
                subset=[r for r in rows if r["cohort"]==cohort and (regime=="pooled" or r["regime"]==regime)]
                result[cohort][regime]={k:metrics(subset,k) for k in ("raw","calibrated","uniform","population","type_prior","oracle")}
        report[b]=dict(cohorts=result,fit=fit,process=receipt);allrows+=rows
    w=report["verdict-small"]["cohorts"]["fresh"]["pooled"];e=report["e5-small"]["cohorts"]["fresh"]["pooled"]
    report["gates"]={"raw_vs_base":w["raw"]["mse"]<e["raw"]["mse"],"calibrated_vs_raw":w["calibrated"]["mse"]<w["raw"]["mse"],"calibrated_vs_prior":w["calibrated"]["mse"]<w["type_prior"]["mse"],"regret_vs_prior":w["calibrated"]["mean_regret"]<w["type_prior"]["mean_regret"]}
    if audit:
        assert allrows==read(out/"rows.jsonl") and report==json.loads((out/"report.json").read_text())
        (out/"audit.json").write_text(js({"verified_memos":240,"verified_options":4,"verified_logits":480,"scalar_cosine":True,"calibration_recomputed":True}))
    else:
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in allrows));(out/"report.json").write_text(js(report))
    return report
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path)
    p.add_argument("--prepare",action="store_true");p.add_argument("--backend",choices=BACKENDS);p.add_argument("--audit",action="store_true")
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    if a.prepare:(a.output/"prompt-manifest.json").write_text(js(prepare(a.source)));return
    if a.backend:infer(a.source,a.workspace,a.output,a.backend);return
    print(js(score(a.source,a.output,a.audit)))
if __name__=="__main__":main()
