"""Calibrate actual restricted next-token choices without changing base weights."""
import argparse,hashlib,json,math,re,subprocess,sys,time
from pathlib import Path
from tools.x271_model_probe import ROOT,STATES
from tools.x333_capacity_probe import extract_preflight
from tools.x336_boolq_compose import BACKENDS,FACTS,load,fixture as x336,rotate,h,j,label
from tools.x338_prior_commitment import fixture as x338
def run(workspace,out,backend):
    family,filename,rev,sha,loops=STATES[backend]
    runtime=workspace/family/"llama.cpp"; weights=workspace/family/filename
    if subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()!=rev:
        raise ValueError("runtime mismatch")
    with weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=sha: raise ValueError("weight mismatch")
    lib=runtime/"build/bin"; exe=out/(backend+".bin")
    subprocess.run(["g++","-O2","-std=c++17","-I",str(runtime/"include"),"-I",str(runtime/"ggml/include"),
        str(ROOT/"tools/model_probe_logits.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),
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
SALT="x340-frozen-logit-calibration-v1:"
SPLITS=("cal","held")
def fixture(src):
    used={c[k]["passage"] for fn in (x336,x338) for c in fn(src) for k in ("a","b")}
    qs=set();b={"YES":[],"NO":[]}
    for i,r in sorted(enumerate(load(src,"validation")),key=lambda x:h(SALT+str(x[0]))):
        p,q=r["passage"],r["question"]
        if p in used or q.casefold() in qs or not 150<=len(p.encode())<=580 or not 10<=len(q.encode())<=100 or any(z in p+q for z in "\t\r\n"):continue
        g=label(r)
        if len(b[g])>=24:continue
        b[g].append(dict(idx=i,source=h(j(r)),**r));used.add(p);qs.add(q.casefold())
        if min(map(len,b.values()))==24:break
    return {s:[r for i in range(k*12,(k+1)*12) for g in ("YES","NO") for r in [b[g][i]]] for k,s in enumerate(SPLITS)}
def prompt(r,opts):
    return f"Answer the yes/no question only from the passage. Passage: {r['passage']} Question: {r['question']}? Choose YES or NO; UNKNOWN if insufficient evidence, CONTRADICTORY if conflicting. Options: "+" ".join(f"{l}) {v}" for l,v in zip("ABCD",opts))+" Answer:"
def prepare(src,out):
    for s,rs in fixture(src).items():
        assert len(rs)==24
        d=out/s;d.mkdir(parents=True,exist_ok=True);m=[];inputs=[]
        for r in rs:
            key=h(SALT+r["source"]);opts=rotate(FACTS,key);p=prompt(r,opts)
            m.append(dict(key=key,idx=r["idx"],source=r["source"],options=opts,prompt_sha256=h(p),split=s))
            inputs.append(key+"\t"+p)
        (d/"manifest.json").write_text(json.dumps(m,sort_keys=True,indent=2)+"\n")
        (d/"inputs.tsv").write_text("\n".join(inputs)+"\n")
def probabilities(z,norm,selected):
    mx=max(z);den=mx+math.log(sum(math.exp(v-mx) for v in z))
    assert z[selected]==mx and norm>=mx-1e-5
    raw=math.exp(z[selected]-den);mass=min(1.,math.exp(den-norm))
    return raw,mass
def calibrate(rows):
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import make_pipeline
    def features(rs):
        return np.array([[math.log(max(1e-8,r["raw_p"])/max(1e-8,1-r["raw_p"])),math.log(max(1e-8,r["label_max_mass"]))] for r in rs])
    ca=[r for r in rows if r["split"]=="cal"];he=[r for r in rows if r["split"]=="held"]
    yc=np.array([int(r["correct"]) for r in ca]);yh=np.array([int(r["correct"]) for r in he]);prior=(int(yc.sum())+1)/(len(yc)+2)
    t=time.process_time()
    if len(set(yc))<2:pc=np.full(24,prior);ph=np.full(24,prior)
    else:
        clf=make_pipeline(StandardScaler(),LogisticRegression(C=1.,random_state=340,solver="liblinear"));clf.fit(features(ca),yc)
        pc=clf.predict_proba(features(ca))[:,1];ph=clf.predict_proba(features(he))[:,1]
    train_cpu=time.process_time()-t
    arms={}
    for name,c,p in (("raw",[r["raw_p"] for r in ca],[r["raw_p"] for r in he]),("constant",[prior]*24,[prior]*24),("calibrated",pc,ph)):
        c,p=np.array(c),np.array(p)
        # Freeze threshold from calibration only, max coverage meeting 90% and >=8 binary proposals.
        elig=[i for i,r in enumerate(ca) if r["restricted"] in FACTS[:2]]
        choices=[]
        for threshold in sorted(set(float(c[i]) for i in elig)):
            ids=[i for i in elig if c[i]>=threshold]
            if len(ids)>=8 and yc[ids].mean()>=.90:choices.append((len(ids),-threshold,threshold))
        threshold=max(choices)[2] if choices else None
        ids=[i for i,r in enumerate(he) if r["restricted"] in FACTS[:2] and threshold is not None and p[i]>=threshold]
        arms[name]=dict(brier=float(np.mean((p-yh)**2)),cal_brier=float(np.mean((c-yc)**2)),threshold=threshold,accepted=len(ids),correct_accepted=int(yh[ids].sum()),wrong_accepted=len(ids)-int(yh[ids].sum()),held_predictions=[float(x) for x in p])
    a=arms["calibrated"];g=dict(brier_gain=a["brier"]<=arms["raw"]["brier"]-.02,beat_constant=a["brier"]<arms["constant"]["brier"],coverage=a["accepted"]>=8,accuracy=a["accepted"]>0 and a["correct_accepted"]>=.9*a["accepted"])
    return dict(cal_correct=int(yc.sum()),held_correct=int(yh.sum()),arms=arms,gates=g),train_cpu
def score(src,out,audit=False):
    import sklearn
    fixtures=fixture(src);rows=[];models={};cpu={};processes={}
    for b in BACKENDS:
        group=[]
        for s in SPLITS:
            d=out/s;rs={r["idx"]:r for r in fixtures[s]};manifest=json.loads((d/"manifest.json").read_text())
            proc=json.loads((d/(b+".receipt.json")).read_text());assert proc["exit"]==0;processes[b+"_"+s]=proc
            lines=(d/(b+".tsv")).read_text().splitlines();assert lines[0].startswith("LOAD\t")
            raw={v.split("\t")[0]:v.split("\t")[1:] for v in lines[1:]};assert len(raw)==24
            pre=json.loads((d/(b+".preflight.json")).read_text());assert {k:int(v) for k,v in pre}=={k:int(v[0]) for k,v in raw.items()}
            for m in manifest:
                r=rs[m["idx"]];opts=m["options"];assert m["prompt_sha256"]==h(prompt(r,opts))
                n,hx,ch,ct,wt,*zs=raw[m["key"]];assert len(zs)==5 and 0<int(n)<=1024 and ch in "ABCD"
                z=list(map(float,zs[:4]));norm=float(zs[4]);selected="ABCD".index(ch);p,mass=probabilities(z,norm,selected);pred=opts[selected];token=bytes.fromhex(hx);native=token.decode(errors="replace").strip()
                group.append(dict(**m,backend=b,gold=label(r),restricted=pred,correct=pred==label(r),native=opts["ABCD".index(native)] if native in tuple("ABCD") else None,raw_sha256=hashlib.sha256(token).hexdigest(),max_logits=z,log_normalizer=norm,raw_p=p,label_max_mass=mass,tokens=int(n),cpu_s=float(ct),wall_s=float(wt)))
        models[b],cpu[b]=calibrate(group);rows+=group
    report=dict(models=models,processes=processes,calibration_cpu_s=cpu,sklearn=sklearn.__version__,rows=len(rows))
    if audit:
        prev=json.loads((out/"report.json").read_text());assert rows==[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()] and all(prev[k]==report[k] for k in ("models","processes","sklearn","rows"))
        (out/"audit.json").write_text(json.dumps(dict(verified_readouts=len(rows),verified_choices=2*len(rows),verified_logits=4*len(rows)),indent=2)+"\n")
    else:
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows));(out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path);p.add_argument("--backend",choices=BACKENDS);p.add_argument("--split",choices=SPLITS);p.add_argument("--prepare-only",action="store_true");p.add_argument("--score",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    if a.score or a.audit:score(a.source,a.output,a.audit)
    else:
        prepare(a.source,a.output)
        if not a.prepare_only:
            d=a.output/a.split;assert (d/"manifest.json").read_bytes()==(ROOT/"runs/X340-dev-001"/(a.split+"-manifest.json")).read_bytes()
            raise SystemExit(run(a.workspace,d,a.backend))
