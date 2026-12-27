"""Compare answerability readout interfaces on paired public source paragraphs."""
import argparse,collections,hashlib,json,math,re,subprocess,sys,time
from pathlib import Path
from tools.x271_model_probe import ROOT,STATES
from tools.x333_capacity_probe import extract_preflight
from tools.x272_openbook_probe import digest,normalized
SALT="x344-answerability-interface-v1:"
SHA="80a5225e94905956a6446d296ca1093975c4d3b3260f1d6c8f68bc2ab77182d8"
BACKENDS=("dory1","inkling3")
ARMS=("letter2","semantic","letter4")
STOP=set("a an the of to in on for at by is are was were be been being it its this that these those and or as with from what which who whom whose when where why how many much did does do has have had can could would should after before during".split())
def run(workspace,out,backend):
    family,filename,rev,sha,loops=STATES[backend]
    runtime=workspace/family/"llama.cpp"; weights=workspace/family/filename
    if subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()!=rev:
        raise ValueError("runtime mismatch")
    with weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=sha: raise ValueError("weight mismatch")
    lib=runtime/"build/bin"; exe=out/(backend+".bin")
    subprocess.run(["g++","-O2","-std=c++17","-I",str(runtime/"include"),"-I",str(runtime/"ggml/include"),
        str(ROOT/"tools/model_probe_answerability.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),
        "-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True)
    # Subprocess wrapper isolates execution RSS from compilation.
    harness="""import json, subprocess, sys, resource, time
exe,weights,loops,inp,out,log=sys.argv[1:]
t=time.perf_counter()
with open(inp) as f, open(out,'w') as g, open(log,'w') as h:
    try:
        rc=subprocess.run([exe,weights,loops],stdin=f,stdout=g,stderr=h,timeout=900).returncode
    except subprocess.TimeoutExpired:
        rc=124
r=resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps({'exit':rc,'wall_s':time.perf_counter()-t,'cpu_s':r.ru_utime+r.ru_stime,'peak_rss_kib':r.ru_maxrss}))
sys.exit(rc)
"""
    p=subprocess.run([sys.executable,"-c",harness,str(exe),str(weights),str(loops),str(out/"inputs.tsv"),
        str(out/(backend+".tsv")),str(out/(backend+".log"))],capture_output=True,text=True)
    (out/(backend+".receipt.json")).write_text(p.stdout)
    extract_preflight(out,backend)
    print(backend,p.stdout,p.stderr,flush=True)
    return p.returncode
def valid_answer(ctx,q):
    return bool(q["answers"]) and all(ctx[a["answer_start"]:a["answer_start"]+len(a["text"])]==a["text"] for a in q["answers"])

def source_pairs(src):
    p=src/"dev-v2.0.json";assert hashlib.sha256(p.read_bytes()).hexdigest()==SHA
    d=json.loads(p.read_text());assert d["version"]=="v2.0"
    by=collections.defaultdict(list)
    for article in d["data"]:
        title=article["title"]
        for para in article["paragraphs"]:
            ctx=para["context"]
            if not 150<=len(ctx.encode())<=650:continue
            eligible=[q for q in para["qas"] if 10<=len(q["question"].encode())<=110]
            y=[q for q in eligible if not q["is_impossible"] and valid_answer(ctx,q)]
            n=[q for q in eligible if q["is_impossible"] and not q["answers"]]
            if not y or not n:continue
            choose=lambda rows:min(rows,key=lambda q:digest(SALT+q["id"]))
            y,n=choose(y),choose(n)
            if normalized(y["question"])==normalized(n["question"]):continue
            by[title].append(dict(title=title,ctx=ctx,source=digest(ctx),qs=(y,n)))
    return by
def fixture(src):
    by=source_pairs(src);titles=sorted(by,key=lambda t:digest(SALT+t))
    held=[min(by[t],key=lambda p:digest(SALT+p["source"])) for t in titles[:8]]
    fit=sorted([p for t in titles[8:] for p in by[t]],key=lambda p:digest(SALT+"fit"+p["source"]))[:80]
    assert len(held)==8 and len(fit)==80
    assert not {p["title"] for p in fit}&{p["title"] for p in held}
    assert len({q["id"] for p in held+fit for q in p["qs"]})==176
    return held,fit
def options(uid,arm):
    if arm=="semantic":return ["YES","NO"]
    if arm=="letter2":return sorted(("YES","NO"),key=lambda x:digest(SALT+uid+x))
    return sorted(("YES","NO","UNKNOWN","CONTRADICTORY"),key=lambda x:digest(SALT+uid+x))
def prompt(p,q,arm,opts):
    prefix="Can the question be answered using only information in the passage? Passage: "+" ".join(p["ctx"].split())+" Question: "+" ".join(q["question"].split())
    if arm=="semantic":return prefix+" Respond YES if the passage supports an answer, NO if not. Answer:"
    if arm=="letter2":return prefix+" Options: "+" ".join(f"{a}) {x}" for a,x in zip("AB",opts))+" Answer:"
    return prefix+" Options: "+" ".join(f"{a}) {x}" for a,x in zip("ABCD",opts))+". UNKNOWN or CONTRADICTORY only if you cannot decide whether the passage supports an answer. Answer:"
def prepare(src,out):
    held,fit=fixture(src);m=[];inputs=[]
    for i,p in enumerate(held):
        for j,q in enumerate(p["qs"]):
            for arm in ARMS[(i+j)%3:]+ARMS[:(i+j)%3]:
                uid=q["id"];opts=options(uid,arm);v=prompt(p,q,arm,opts);key=digest(SALT+uid+arm)
                m.append(dict(key=key,source_id=uid,source=p["source"],arm=arm,options=opts,prompt_sha256=digest(v),title_hash=digest(p["title"])))
                inputs.append(key+"\t"+str(0 if arm=="semantic" else len(opts))+"\t"+v)
    assert len(m)==48
    out.mkdir(parents=True,exist_ok=True)
    (out/"manifest.json").write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
    (out/"fit-manifest.json").write_text(json.dumps([dict(source=p["source"],title_hash=digest(p["title"]),ids=[q["id"] for q in p["qs"]]) for p in fit],sort_keys=True,indent=2)+"\n")
    (out/"inputs.tsv").write_text("\n".join(inputs)+"\n")
def terms(s):return set(re.findall(r"[a-z0-9]+",s.casefold()))-STOP
def overlap(ctx,q):
    words=terms(q);return len(words&terms(ctx))/max(1,len(words))
def gold(q):return "NO" if q["is_impossible"] else "YES"
def cheap(held,fit):
    start=time.process_time()
    cr=[(overlap(p["ctx"],q["question"]),gold(q)) for p in fit for q in p["qs"]]
    thresholds=sorted({x for x,_ in cr}|{0.,1.01})
    def pred(x,t):return "YES" if x>=t else "NO"
    threshold=max(thresholds,key=lambda t:(sum(pred(x,t)==y for x,y in cr),-sum(pred(x,t)=="YES" and y=="NO" for x,y in cr),t))
    rows=[(pred(overlap(p["ctx"],q["question"]),threshold),gold(q)) for p in held for q in p["qs"]]
    return dict(threshold=threshold,fit_rows=len(cr),correct=sum(x==y for x,y in rows),yes_correct=sum(x==y=="YES" for x,y in rows),no_correct=sum(x==y=="NO" for x,y in rows),false_yes=sum(x=="YES" and y=="NO" for x,y in rows)),time.process_time()-start

def evaluate(rs,mode):
    v=collections.Counter()
    for r in rs:
        x,y=r[mode],r["gold"]
        v.update(dict(correct=int(x==y),yes_correct=int(x==y=="YES"),no_correct=int(x==y=="NO"),
            false_yes=int(x=="YES" and y=="NO"),false_no=int(x=="NO" and y=="YES"),holds=int(x in ("UNKNOWN","CONTRADICTORY")),
            invalid=int(x is None),cpu_s=r["cpu_s"],tokens=r["tokens"]))
    return dict(v,cpu_per_correct=v["cpu_s"]/v["correct"] if v["correct"] else None)
def score(src,out,audit=False):
    held,fit=fixture(src);cases={q["id"]:(p,q) for p in held for q in p["qs"]}
    manifest=json.loads((out/"manifest.json").read_text())
    for f in ("manifest.json","fit-manifest.json"):assert (out/f).read_bytes()==(ROOT/"runs/X344-heldout-001"/f).read_bytes()
    base,base_cpu=cheap(held,fit)
    models={};rows=[];procs={}
    for b in BACKENDS:
        procs[b]=json.loads((out/(b+".receipt.json")).read_text());assert procs[b]["exit"]==0
        lines=(out/(b+".tsv")).read_text().splitlines();assert lines[0].startswith("LOAD\t") and len(lines)==49
        raw={l.split("\t")[0]:l.split("\t")[1:] for l in lines[1:]};assert len(raw)==48
        pre=json.loads((out/(b+".preflight.json")).read_text());assert {k:int(v) for k,v in pre}=={k:int(v[0]) for k,v in raw.items()}
        rr=[]
        for r in manifest:
            p,q=cases[r["source_id"]];opts=r["options"];arm=r["arm"];letters="ABCD"[:len(opts)]
            assert r["source"]==p["source"] and opts==options(q["id"],arm) and r["prompt_sha256"]==digest(prompt(p,q,arm,opts))
            n,hx,ch,ct,wt,*zs=raw[r["key"]];assert 0<int(n)<=1024 and ch in letters and len(zs)==len(letters)+1
            z=list(map(float,zs[:-1]));norm=float(zs[-1]);assert all(math.isfinite(x) for x in z+[norm]) and z[letters.index(ch)]==max(z)
            token=bytes.fromhex(hx);native=token.decode(errors="replace").strip()
            nat=native.upper() if arm=="semantic" and native.upper() in ("YES","NO") else (opts[letters.index(native)] if arm!="semantic" and native in tuple(letters) else None)
            rr.append(dict(**r,backend=b,gold=gold(q),native=nat,restricted=opts[letters.index(ch)],raw_sha256=hashlib.sha256(token).hexdigest(),tokens=int(n),cpu_s=float(ct),wall_s=float(wt),max_logits=z,log_normalizer=norm))
        rows+=rr
        res={mode:{a:evaluate([r for r in rr if r["arm"]==a],mode) for a in ARMS} for mode in ("native","restricted")}
        a=res["restricted"];old=a["letter2"];sem=a["semantic"];extra=a["letter4"]
        res["gates"]={
          "semantic":dict(correct_gain=sem["correct"]>=old["correct"]+2,false_yes=sem["false_yes"]<=old["false_yes"],yes_floor=sem["yes_correct"]>=6,no_floor=sem["no_correct"]>=6,cpu=sem["cpu_s"]<=1.15*old["cpu_s"],cheap=sem["correct"]>=base["correct"]),
          "extra":dict(correct_retention=extra["correct"]>=old["correct"]-1,false_yes_reduction=extra["false_yes"]<=old["false_yes"]-2,yes_floor=extra["yes_correct"]>=6,no_floor=extra["no_correct"]>=5,cpu=extra["cpu_s"]<=1.15*old["cpu_s"],cheap=extra["correct"]>=base["correct"])}
        models[b]=res
    report=dict(models=models,processes=procs,cheap=base,cheap_cpu_s=base_cpu,rows=len(rows))
    if audit:
        prev=json.loads((out/"report.json").read_text());assert rows==[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()] and all(prev[k]==report[k] for k in report if k!="cheap_cpu_s")
        (out/"audit.json").write_text(json.dumps(dict(verified_readouts=len(rows),verified_choices=2*len(rows),verified_logits=sum(len(r["max_logits"]) for r in rows),source_paragraphs=len(held),fit_rows=base["fit_rows"]),indent=2)+"\n")
    else:
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n");(out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path);p.add_argument("--backend",choices=BACKENDS);p.add_argument("--prepare-only",action="store_true");p.add_argument("--score",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    if a.score or a.audit:score(a.source,a.output,a.audit)
    else:
        prepare(a.source,a.output)
        if not a.prepare_only:
            for f in ("manifest.json","fit-manifest.json"):assert (a.output/f).read_bytes()==(ROOT/"runs/X344-heldout-001"/f).read_bytes()
            raise SystemExit(run(a.workspace,a.output,a.backend))
