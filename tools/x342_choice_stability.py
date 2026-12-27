"""Frozen answerable OpenBookQA option stability and matched permutation control."""
import argparse,collections,hashlib,json,math,subprocess,sys
from pathlib import Path
from tools.x271_model_probe import ROOT,STATES
from tools.x333_capacity_probe import extract_preflight
from tools.x272_openbook_probe import read,digest,normalized,SALT as X272
from tools.x273_chat_probe import SALT_NEW as X273
from tools.x274_final_probe import NEW_SALT as X274
from tools.x275_depth_probe import NEW as X275
BACKENDS=("dory1","inkling3")
ARMS=("base","perm","aug")
POLICIES=("base","perm","aug","stable_perm","stable_aug","stable_perm_aug")
SALT="x342-choice-stability-v1:"
UNKNOWN="HOLD"
def run(workspace,out,backend):
    family,filename,rev,sha,loops=STATES[backend]
    runtime=workspace/family/"llama.cpp"; weights=workspace/family/filename
    if subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()!=rev:
        raise ValueError("runtime mismatch")
    with weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=sha: raise ValueError("weight mismatch")
    lib=runtime/"build/bin"; exe=out/(backend+".bin")
    subprocess.run(["g++","-O2","-std=c++17","-I",str(runtime/"include"),"-I",str(runtime/"ggml/include"),
        str(ROOT/"tools/model_probe_choice_stability.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),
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
def fixture(src):
    data=read(src,"additional-test",["id","question_stem","choices"])
    by={r["id"]:r for r in data};assert len(by)==500
    old=set()
    for salt,n in ((X272,24),(X273,12),(X274,8),(X275,36)):
        old.update(sorted(set(by)-old,key=lambda k:digest(salt+k))[:n])
    seen={normalized(by[k]["question_stem"]) for k in old}
    cases=[]
    for k in sorted(set(by)-old,key=lambda k:digest(SALT+k)):
        r=by[k];q=" ".join(r["question_stem"].split());choices=dict(zip(r["choices"]["label"],r["choices"]["text"]))
        if normalized(q) in seen or set(choices)!=set("ABCD") or len(set(normalized(x) for x in choices.values()))!=4:continue
        if any(normalized(x) in ("cannot be determined","i don't know","unknown") for x in choices.values()):continue
        if len(q.encode())+sum(len(x.encode()) for x in choices.values())>500:continue
        seen.add(normalized(q));opts=sorted("ABCD",key=lambda a:digest(SALT+k+a))
        n=1+int(digest(SALT+k+"perm")[:8],16)%3;perm=opts[n:]+opts[:n]
        at=int(digest(SALT+k+"insert")[:8],16)%5;aug=perm[:at]+[UNKNOWN]+perm[at:]
        cases.append(dict(id=k,q=q,choices=choices,opts=dict(base=opts,perm=perm,aug=aug)))
        if len(cases)==16:break
    assert len(cases)==16
    return cases

def prompt(c,arm):
    opts=c["opts"][arm]
    return "Answer the question using the listed choices. Question: "+c["q"]+" Choices: "+" ".join(
        f"{a}) "+("Cannot be determined" if x==UNKNOWN else " ".join(c["choices"][x].split()))
        for a,x in zip("ABCDE",opts))+" Answer:"

def prepare(src,out):
    rows=[];inputs=[]
    for i,c in enumerate(fixture(src)):
        for arm in ARMS[i%3:]+ARMS[:i%3]:
            key=digest(SALT+c["id"]+arm);p=prompt(c,arm);opts=c["opts"][arm]
            rows.append(dict(key=key,source_id=c["id"],arm=arm,options=opts,prompt_sha256=digest(p)))
            inputs.append(key+"\t"+str(len(opts))+"\t"+p)
    assert len(rows)==48
    out.mkdir(parents=True,exist_ok=True)
    (out/"manifest.json").write_text(json.dumps(rows,sort_keys=True,indent=2)+"\n")
    (out/"inputs.tsv").write_text("\n".join(inputs)+"\n")

def stable(a,b):
    return a if a not in (None,UNKNOWN) and a==b else UNKNOWN

def policy_scores(rows,mode):
    cases=collections.defaultdict(dict)
    for r in rows:cases[r["source_id"]][r["arm"]]=r
    metrics={p:collections.Counter() for p in POLICIES}
    for c in cases.values():
        assert set(c)==set(ARMS)
        a,b,d=[c[x][mode] for x in ARMS];gold=c["base"]["gold"]
        for p,val,used in (("base",a,("base",)),("perm",b,("perm",)),("aug",d,("aug",)),
                ("stable_perm",stable(a,b),("base","perm")),("stable_aug",stable(a,d),("base","aug")),
                ("stable_perm_aug",stable(b,d),("perm","aug"))):
            # Each paired policy has its own originating one-call baseline.
            origin=b if p=="stable_perm_aug" else a
            m=metrics[p];ok=val==gold;wrong=val not in (None,UNKNOWN) and not ok
            m.update(dict(correct=int(ok),wrong=int(wrong),hold=int(val==UNKNOWN),invalid=int(val is None),
                discarded_correct=int(origin==gold and not ok),composite=int(wrong or (origin==gold and val in (None,UNKNOWN))),
                forwards=len(used),cpu_s=sum(c[x]["cpu_s"] for x in used),input_tokens=sum(c[x]["tokens"] for x in used)))
    out={}
    for p,m in metrics.items():
        out[p]=dict(m,accepted=m["correct"]+m["wrong"],precision=m["correct"]/(m["correct"]+m["wrong"]) if m["correct"]+m["wrong"] else None,cpu_per_correct=m["cpu_s"]/m["correct"] if m["correct"] else None)
    return out

def score(src,out,audit=False):
    # Source labels loaded only now. Verify both source identities and all choices.
    data=read(src,"main-test",["id","question_stem","choices","answerKey"])
    main={r["id"]:r for r in data};add={r["id"]:r for r in read(src,"additional-test",["id","question_stem","choices"])}
    assert len(main)==500 and set(main)==set(add)
    assert all(main[k]["question_stem"]==add[k]["question_stem"] and main[k]["choices"]==add[k]["choices"] for k in main)
    cases={r["id"]:r for r in fixture(src)}
    manifest=json.loads((out/"manifest.json").read_text())
    assert (out/"manifest.json").read_bytes()==(ROOT/"runs/X342-heldout-001/manifest.json").read_bytes()
    assert len(manifest)==48
    rows=[];procs={};models={}
    for b in BACKENDS:
        proc=json.loads((out/(b+".receipt.json")).read_text());assert proc["exit"]==0;procs[b]=proc
        lines=(out/(b+".tsv")).read_text().splitlines();assert lines[0].startswith("LOAD\t") and len(lines)==49
        raw={l.split("\t")[0]:l.split("\t")[1:] for l in lines[1:]};assert len(raw)==48
        pre=json.loads((out/(b+".preflight.json")).read_text());assert {k:int(v) for k,v in pre}=={k:int(v[0]) for k,v in raw.items()}
        rs=[]
        for r in manifest:
            c=cases[r["source_id"]];opts=r["options"];p=prompt(c,r["arm"]);letters="ABCDE"[:len(opts)]
            assert opts==c["opts"][r["arm"]] and r["prompt_sha256"]==digest(p)
            n,hx,ch,ct,wt,*zs=raw[r["key"]];assert 0<int(n)<=1024 and ch in letters and len(zs)==6
            logits=list(map(float,zs[:5]));norm=float(zs[5]);assert all(math.isfinite(v) for v in logits+[norm])
            assert logits[letters.index(ch)]==max(logits[:len(letters)])
            native=bytes.fromhex(hx).decode(errors="replace").strip();gold=main[c["id"]]["answerKey"];assert gold in "ABCD"
            rs.append(dict(**r,backend=b,gold=gold,native=opts[letters.index(native)] if native in tuple(letters) else None,
              restricted=opts[letters.index(ch)],raw_sha256=hashlib.sha256(bytes.fromhex(hx)).hexdigest(),
              tokens=int(n),cpu_s=float(ct),wall_s=float(wt),max_logits=logits,log_normalizer=norm))
        rows+=rs
        m={mode:policy_scores(rs,mode) for mode in ("native","restricted")};s=m["restricted"];base=s["base"];aug=s["stable_aug"];perm=s["stable_perm"]
        m["gates"]=dict(keep_correct=aug["correct"]>=math.ceil(.8*base["correct"]),minimum_correct=aug["correct"]>=4,
            reduce_wrong=aug["wrong"]<=base["wrong"]-2,composite_improvement=aug["composite"]<=base["composite"]-2,
            beat_permutation_composite=aug["composite"]<perm["composite"],cpu_ratio=aug["cpu_s"]<=2.5*base["cpu_s"])
        models[b]=m
    report=dict(models=models,processes=procs,rows=len(rows),source_identity_checks=500)
    if audit:
        assert rows==[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()] and report==json.loads((out/"report.json").read_text())
        (out/"audit.json").write_text(json.dumps(dict(verified_readouts=len(rows),verified_choices=2*len(rows),verified_logits=5*len(rows),source_identity_checks=500),indent=2)+"\n")
    else:
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n");(out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path);p.add_argument("--backend",choices=BACKENDS);p.add_argument("--prepare-only",action="store_true");p.add_argument("--score",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    if a.score or a.audit:score(a.source,a.output,a.audit)
    else:
        prepare(a.source,a.output)
        if not a.prepare_only:
            assert (a.output/"manifest.json").read_bytes()==(ROOT/"runs/X342-heldout-001/manifest.json").read_bytes()
            raise SystemExit(run(a.workspace,a.output,a.backend))
