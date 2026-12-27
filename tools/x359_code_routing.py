"""Compare frozen label scoring and first-party bounded interpreter; external code is data."""
import argparse,collections,hashlib,json,math,statistics,time
from pathlib import Path
from tools.x359_bounded_python import admission,interpret,inputs,literal,strict_eq,Unsupported
from tools.x344_answerability_interface import run as run_llm,STATES,BACKENDS
from tools.x354_probability_forecast import restricted_prob
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/"runs/X359-heldout-001"
SALT="x359-code:"
def js(x):return json.dumps(x,indent=2,sort_keys=True)+"\n"
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def load(p):return json.loads(p.read_text())
def read_source(source):
    pin=load(DEST/"source-manifest.json")
    for f,h in pin["files"].items():assert hashlib.sha256((source/f).read_bytes()).hexdigest()==h
    rows=[json.loads(l) for l in (source/"data/cruxeval.jsonl").read_text().splitlines()]
    assert len(rows)==len({r["id"] for r in rows})==800;return rows
def eligible(rows):
    values={};inp_ok=set()
    for r in rows:
        try:values[r["id"]]=literal(r["output"])
        except (ValueError,SyntaxError,TypeError,RecursionError,OverflowError):pass
        try:inputs(r["input"]);inp_ok.add(r["id"])
        except (ValueError,SyntaxError,TypeError,RecursionError,OverflowError):pass
    candidates=[]
    for r in rows:
        uid=r["id"]
        if uid not in values or uid not in inp_ok:continue
        opts=[q for q in rows if q["id"] in values and type(values[uid])==type(values[q["id"]]) and not strict_eq(values[uid],values[q["id"]])]
        if not opts:continue
        d=min(opts,key=lambda q:(abs(len(q["output"])-len(r["output"])),sha(SALT+uid+":"+q["id"])))
        candidates.append(dict(case_id=uid,code=r["code"],input=r["input"],reference=r["output"],distractor=d["output"],distractor_id=d["id"],admitted=admission(r["code"])))
    return candidates
def prompt(r,options):
    # Actual code and literal values serialized as single-line JSON strings; no hidden result.
    return "Predict the result of the Python function f for the supplied arguments. Code (JSON string, escaped newline means line break): "+json.dumps(r["code"],ensure_ascii=True)+". Arguments (Python literal text): "+json.dumps(r["input"],ensure_ascii=True)+". Which output is correct? "+ " ".join(f"{a}) {json.dumps(v,ensure_ascii=True)}" for a,v in zip("AB",options))+". Answer:"
def prepare(source):
    rows=read_source(source);cand=eligible(rows);held=[]
    counts={}
    for flag in (True,False):
        z=sorted((r for r in cand if r["admitted"]==flag),key=lambda r:sha(SALT+r["case_id"]))
        counts[str(flag)]=len(z);assert len(z)>=12;held+=z[:12]
    rs=[];lines=[]
    for r in held:
        first=int(sha(SALT+"order:"+r["case_id"])[0],16)%2
        for order in (first,1-first):
            opts=[r["reference"],r["distractor"]]
            if order:opts.reverse()
            key=sha(SALT+r["case_id"]+str(order));p=prompt(r,opts)
            rs.append(dict(case_id=r["case_id"],key=key,order=order,options=opts,reference=r["reference"],admitted=r["admitted"],prompt_sha256=sha(p)))
            lines.append(key+"\t2\t"+p)
    assert len(rs)==len({r["key"] for r in rs})==48
    return dict(source_cases=800,eligible_counts=counts,held=held,rows=rs,model_pins={b:list(STATES[b]) for b in BACKENDS}),"\n".join(lines)+"\n"
def interpreter_report(source):
    rows=read_source(source);result=[];start=time.process_time()
    for r in rows:
        t=time.process_time();a=admission(r["code"]);ok,v,steps,reason=interpret(r["code"],r["input"]) if a else (False,None,0,"static_rejection")
        spent=time.process_time()-t
        answer=repr(v) if ok else None
        try:correct=ok and strict_eq(v,literal(r["output"]))
        except (ValueError,SyntaxError,TypeError,OverflowError,RecursionError):correct=False
        if ok:
            # Publish only a literal text value that independently parses back to exactly the same type/value.
            try:serializable=strict_eq(v,literal(answer))
            except (ValueError,SyntaxError,TypeError,OverflowError,RecursionError):serializable=False
            if not serializable:ok=False;answer=None;correct=False;reason="output_not_lossless_literal"
        result.append(dict(case_id=r["id"],admitted=a,emitted=ok,answer=answer,correct=correct,steps=steps,reason=reason,cpu_s=spent))
    summary=dict(n=len(result),admitted=sum(r["admitted"] for r in result),emitted=sum(r["emitted"] for r in result),correct=sum(r["correct"] for r in result),cpu_s=time.process_time()-start)
    summary["agreement"]=summary["correct"]/summary["emitted"] if summary["emitted"] else 0.
    return result,summary
def parse_raw(out,b,manifest):
    receipt=load(out/(b+".receipt.json"));lines=(out/(b+".tsv")).read_text().splitlines();assert lines[0].startswith("LOAD\t")
    raw={l.split("\t")[0]:l.split("\t")[1:] for l in lines[1:]};assert list(raw)==[r["key"] for r in manifest[:len(raw)]] and len(raw)==len(lines)-1
    pf=dict(load(out/(b+".preflight.json")));assert set(pf)=={r["key"] for r in manifest}
    assert len(raw)<=48
    if receipt["exit"]==0:assert len(raw)==48
    result=[]
    for m in manifest[:len(raw)]:
        n,hx,ch,ct,wt,z1,z2,zn=raw[m["key"]];z=list(map(float,[z1,z2,zn]));idx=m["options"].index(m["reference"])
        assert ch in "AB" and z["AB".index(ch)]==max(z[:2]) and all(map(math.isfinite,z))
        assert 0<int(n)<=1024 and int(n)==int(pf[m["key"]])
        assert all(math.isfinite(float(x)) and float(x)>=0 for x in (ct,wt))
        result.append(dict(**m,backend=b,q=restricted_prob(z[idx],z[1-idx]),chosen=m["options"]["AB".index(ch)],label_logits=z[:2],normalizer=z[2],cpu_s=float(ct),wall_s=float(wt),tokens=int(n),native_sha256=hashlib.sha256(bytes.fromhex(hx)).hexdigest()))
    return result,receipt
def choice(a,b):
    return min((a,b),key=lambda x:(len(x),x))
def calc(rs,held,interpreter):
    d={};h={r["case_id"]:r for r in held};iv={r["case_id"]:r for r in interpreter}
    for r in rs:d.setdefault(r["case_id"],{})[r["order"]]=r
    pairs=[]
    for uid,a in d.items():
        if set(a)!={0,1}:continue
        r=h[uid];v=iv[uid];x,y=a[0],a[1];p=(x["q"]+y["q"])/2
        gold=r["reference"];distr=r["distractor"];model=gold if p>.5 else distr if p<.5 else choice(gold,distr)
        accepted=None
        if v["admitted"] and v["emitted"]:
            got=literal(v["answer"]);opts=[o for o in (gold,distr) if strict_eq(got,literal(o))]
            if len(opts)==1:accepted=opts[0]
        pairs.append(dict(case_id=uid,admitted=r["admitted"],q0=x["q"],q1=y["q"],model=model,consistent=x["chosen"] if x["chosen"]==y["chosen"] else None,interpreter=accepted,hybrid=accepted if accepted is not None else model,gold=gold,cheap=choice(gold,distr),forward_cpu_s=x["cpu_s"]+y["cpu_s"]))
    def summary(z):
        n=len(z);i=[r for r in z if r["interpreter"] is not None];c=[r for r in z if r["consistent"] is not None];cpu=sum(r["forward_cpu_s"] for r in z)
        return dict(n=n,short_correct=sum(r["cheap"]==r["gold"] for r in z),model_correct=sum(r["model"]==r["gold"] for r in z),hybrid_correct=sum(r["hybrid"]==r["gold"] for r in z),consistent_answered=len(c),consistent_correct=sum(r["consistent"]==r["gold"] for r in c),interpreter_accepted=len(i),interpreter_wrong=sum(r["interpreter"]!=r["gold"] for r in i),order_gap=statistics.fmean(abs(r["q0"]-r["q1"]) for r in z) if n else None,disagreements=n-len(c),cpu_s=cpu,avoided_cpu_s=sum(r["forward_cpu_s"] for r in i),avoided_forwards=2*len(i))
    g={k:summary([r for r in pairs if k=="pooled" or r["admitted"]==(k=="admitted")]) for k in ("admitted","rejected","pooled")}
    g["orders"]={str(o):{"n":sum(r["order"]==o for r in rs),"correct":sum(r["order"]==o and r["chosen"]==r["reference"] for r in rs)} for o in (0,1)}
    p=g["pooled"];g["gates"]={"admitted_no_wrong":g["admitted"]["n"]==12 and g["admitted"]["interpreter_accepted"]>=8 and g["admitted"]["interpreter_wrong"]==0,"hybrid_accuracy":p["n"]==24 and p["hybrid_correct"]>=p["model_correct"],"avoided_cpu":p["n"]==24 and p["cpu_s"]>0 and p["avoided_cpu_s"]/p["cpu_s"]>=1/3}
    return g,pairs
def score(source,out,audit=False):
    m,inp=prepare(source);assert m==load(DEST/"manifest.json") and inp==(out/"inputs.tsv").read_text()
    iv,summary=interpreter_report(source);full_gates=dict(coverage=summary["emitted"]>=100,agreement=summary["agreement"]>=.99)
    rows=[];report={"interpreter":summary,"interpreter_gates":full_gates,"models":{}};pairs=[]
    for b in BACKENDS:
        a,receipt=parse_raw(out,b,m["rows"]);g,p=calc(a,m["held"],iv);rows+=a;pairs+=[dict(backend=b,**x) for x in p];report["models"][b]=dict(**g,process=receipt)
    if audit:
        old=load(out/"report.json");assert report["models"]==old["models"] and report["interpreter_gates"]==old["interpreter_gates"]
        assert {k:v for k,v in summary.items() if k!="cpu_s"}=={k:v for k,v in old["interpreter"].items() if k!="cpu_s"}
        assert rows==load(out/"rows.json") and pairs==load(out/"pairs.json")
        assert [{k:v for k,v in r.items() if k!="cpu_s"} for r in iv]==[{k:v for k,v in r.items() if k!="cpu_s"} for r in load(out/"interpreter.json")]
        (out/"audit.json").write_text(js(dict(source_cases=len(iv),verified_llm_rows=len(rows),verified_label_logits=2*len(rows),verified_pairs=len(pairs),verified_prompts=len(m["rows"]))))
    else:
        for name,v in (("report",report),("rows",rows),("pairs",pairs),("interpreter",iv)):(out/(name+".json")).write_text(js(v))
    return report
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--prepare",action="store_true");p.add_argument("--backend",choices=BACKENDS);p.add_argument("--workspace",type=Path);p.add_argument("--audit",action="store_true")
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    if a.prepare:
        m,inp=prepare(a.source);(a.output/"manifest.json").write_text(js(m));(a.output/"inputs.tsv").write_text(inp);return
    if a.backend:
        m,inp=prepare(a.source);assert m==load(DEST/"manifest.json") and inp==(a.output/"inputs.tsv").read_text();raise SystemExit(run_llm(a.workspace,a.output,a.backend))
    print(js(score(a.source,a.output,a.audit)))
if __name__=="__main__":main()
