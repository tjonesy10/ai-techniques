"""Actual eager/lazy model process comparison. Source payloads remain local."""
from __future__ import annotations
import argparse, hashlib, json, math, resource, statistics, subprocess, sys, time
from pathlib import Path
from tools.x367_livecode_complete_call import load, normalize, outcome
from tools.x359_bounded_python import admission, interpret, literal, strict_eq
from tools.x344_answerability_interface import STATES, BACKENDS
from tools.x354_probability_forecast import restricted_prob
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/"runs/X368-heldout-001"
SALT="x368:"
def sha(x):
    return hashlib.sha256(x.encode() if isinstance(x,str) else x).hexdigest()
def js(x):
    return json.dumps(x,sort_keys=True,indent=2)+"\n"
def typed(text):
    try:return True,literal(text)
    except (ValueError,SyntaxError,TypeError,OverflowError,RecursionError,AttributeError):return False,None
def admitted_value(r):
    c,i,why=normalize(r["code"],r["input"],r["function_name"])
    if c is None or not admission(c):return False,None
    ok,v,steps,reason=interpret(c,i)
    if ok:
        valid,w=typed(repr(v))
        if valid and strict_eq(v,w):return True,v
    return False,None
def prompt(r,options):
    return ("Predict the result of the supplied Python function call. Code (JSON-encoded with escaped newlines): "
        +json.dumps(r["code"],ensure_ascii=True)+". Call: "+json.dumps(r["input"],ensure_ascii=True)
        +". Which output is correct? A) "+json.dumps(options[0],ensure_ascii=True)
        +" B) "+json.dumps(options[1],ensure_ascii=True)+". Answer:")
def prepare(source):
    rows=load(source)
    contests=sorted({r["contest_id"] for r in rows},key=lambda c:sha("x368-contest:"+str(c)))
    held=set(contests[:20]);pool=[]
    for r in rows:
        ok,v=typed(r["output"])
        if r["contest_id"] not in held and ok and len(r["output"])<=250:pool.append((r,v))
    candidates=[]
    for r in rows:
        if r["contest_id"] not in held or len(r["code"])>1000 or len(r["input"])>300 or len(r["output"])>250:continue
        ok,v=typed(r["output"])
        if not ok:continue
        opts=[d for d,w in pool if type(v)==type(w) and not strict_eq(v,w)]
        if not opts:continue
        d=min(opts,key=lambda d:(abs(len(r["output"])-len(d["output"])),sha("x368-distractor:"+r["id"]+":"+d["id"])))
        both=[r["output"],d["output"]]
        if max(len(prompt(r,both)),len(prompt(r,both[::-1])))>2200:continue
        em,_=admitted_value(r)
        candidates.append((r,d,em))
    candidates.sort(key=lambda z:sha(SALT+z[0]["id"]))
    used=set()
    def take(flag,n):
        picks=[]
        for r,d,em in candidates:
            if em==flag and r["question_id"] not in used:
                used.add(r["question_id"]);picks.append((r,d,em))
                if len(picks)==n:return picks
        raise ValueError("insufficient distinct candidates, no substitute")
    groups={"admitted":take(True,6),"mixed":take(True,2)+take(False,4)}
    for name,z in groups.items():z.sort(key=lambda q:sha(SALT+q[0]["id"]))
    def meta(r,d,em):
        vals=[r["output"],d["output"]]
        first=int(sha(SALT+"order:"+r["id"])[0],16)%2
        opts=[vals if o==0 else vals[::-1] for o in (first,1-first)]
        return dict(id_sha256=sha(r["id"]),question_sha256=sha(str(r["question_id"])),contest_sha256=sha(str(r["contest_id"])),
                    distractor_sha256=sha(d["id"]),emitted=em,code_sha256=sha(r["code"]),input_sha256=sha(r["input"]),
                    orders=[first,1-first],option_digests=[[sha(a) for a in q] for q in opts],
                    prompts=[sha(prompt(r,q)) for q in opts])
    manifest=dict(source_rows=479,held_contests=[sha(str(c)) for c in contests[:20]],distractor_contests=[sha(str(c)) for c in contests[20:]],
                  candidates=len(candidates),candidate_emitted=sum(r[2] for r in candidates),
                  mixes={k:[meta(*z) for z in v] for k,v in groups.items()},model_pins={b:list(STATES[b]) for b in BACKENDS})
    return manifest,groups

def read(p):
    return json.loads(p.read_text())
def frozen_mix(source,mix):
    manifest=read(DEST/"manifest.json")
    by={sha(r["id"]):r for r in load(source)}
    cases=[]
    for meta in manifest["mixes"][mix]:
        r,d=by[meta["id_sha256"]],by[meta["distractor_sha256"]]
        assert sha(r["code"])==meta["code_sha256"] and sha(r["input"])==meta["input_sha256"]
        assert sha(str(r["question_id"]))==meta["question_sha256"] and sha(str(r["contest_id"]))==meta["contest_sha256"]
        assert sha(str(d["contest_id"])) in manifest["distractor_contests"]
        vals=[r["output"],d["output"]]
        opts=[vals if o==0 else vals[::-1] for o in meta["orders"]]
        strs=[prompt(r,op) for op in opts]
        assert [[sha(a) for a in op] for op in opts]==meta["option_digests"]
        assert [sha(s) for s in strs]==meta["prompts"]
        cases.append((meta,r,opts,strs))
    return cases

def probe_inputs(cases):
    return [(sha(m["id_sha256"]+":"+str(i)),m["id_sha256"],i,m["option_digests"][i],s)
            for m,r,opts,strs in cases for i,s in enumerate(strs)]

def interpreter(case):
    m,r,opts,_=case
    ok,v=admitted_value(r)
    matching=[]
    if ok:
        for a in opts[0]:
            valid,w=typed(a)
            if valid and strict_eq(v,w):matching.append(sha(a))
    return dict(emitted=ok,output_sha256=sha(repr(v)) if ok else None,
                choice=matching[0] if len(matching)==1 else None)

def prep(workspace,out,b):
    family,filename,rev,digest,loops=STATES[b]
    runtime=workspace/family/"llama.cpp"; weights=workspace/family/filename
    assert subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()==rev
    with weights.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==digest
    lib=runtime/"build/bin"; exe=out/(b+".bin")
    subprocess.run(["g++","-O2","-std=c++17","-I",str(runtime/"include"),"-I",str(runtime/"ggml/include"),
                    str(ROOT/"tools/model_probe_x368.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),
                    "-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True)
    (out/(b+".pin.json")).write_text(js(dict(runtime=rev,weights=digest,loops=loops,exe_sha256=sha(exe.read_bytes()))))

def forward(workspace,binpath,output,b,pending):
    family,filename,rev,digest,loops=STATES[b]
    rows=probe_inputs(pending)
    inp=output/"inputs.tsv";inp.write_text("".join(k+"\t2\t"+s+"\n" for k,_,_,_,s in rows))
    exe=binpath/(b+".bin")
    assert sha(exe.read_bytes())==read(binpath/(b+".pin.json"))["exe_sha256"]
    t=time.perf_counter()
    raw=output/"raw.tsv";log=output/"raw.log"
    with inp.open() as f,raw.open("w") as g,log.open("w") as h:
        try:rc=subprocess.run([str(exe),str(workspace/family/filename),str(loops)],stdin=f,stdout=g,stderr=h,timeout=900).returncode
        except subprocess.TimeoutExpired:rc=124
    usage=resource.getrusage(resource.RUSAGE_CHILDREN)
    receipt=dict(exit=rc,wall_s=time.perf_counter()-t,cpu_s=usage.ru_utime+usage.ru_stime,
                 peak_rss_kib=usage.ru_maxrss,requested=len(rows),input_sha256=sha(inp.read_bytes()))
    lines=raw.read_text().splitlines()
    check={}
    for line in log.read_bytes().splitlines():
        if line.startswith(b"X333_PRECHECK\t"):
            k,n=line.decode("ascii").split("\t")[1:];assert k not in check;check[k]=int(n)
    receipt["preflight"]=check
    receipt["load"]=None
    if lines and lines[0].startswith("LOAD\t"):
        _,ct,wt=lines.pop(0).split("\t");receipt["load"]=dict(cpu_s=float(ct),wall_s=float(wt))
    assert len(lines)<=len(rows)
    records=[]
    if rc==0:assert len(lines)==len(rows)
    for row,line in zip(rows,lines):
        k,cid,i,opts,_=row
        key,n,hx,ch,ct,wt,za,zb,zn=line.split("\t")
        z=list(map(float,(za,zb,zn)));assert key==k and int(n)==check[k] and 0<int(n)<=1024
        assert all(map(math.isfinite,z)) and ch in "AB" and z["AB".index(ch)]==max(z[:2])
        records.append(dict(key=k,id=cid,order=i,options=opts,logits=z[:2],normalizer=z[2],
                            native_sha256=sha(bytes.fromhex(hx)),tokens=int(n),chosen=opts["AB".index(ch)],
                            cpu_s=float(ct),wall_s=float(wt)))
    return receipt,records

def pair(rows):
    groups={}
    for r in rows:groups.setdefault(r["id"],[]).append(r)
    result={}
    for cid,rs in groups.items():
        if len(rs)!=2:continue
        assert {x["order"] for x in rs}=={0,1}
        candidate=min(rs[0]["options"]);other=max(rs[0]["options"])
        qs=[]
        for r in rs:
            i=r["options"].index(candidate);qs.append(restricted_prob(r["logits"][i],r["logits"][1-i]))
        q=statistics.fmean(qs)
        result[cid]=dict(choice=candidate if q>=.5 else other,q=q,gap=abs(qs[0]-qs[1]),candidate=candidate)
    return result

def arm(source,workspace,binpath,output,mix,kind,b):
    cases=frozen_mix(source,mix);pending=[];routes={}
    for case in cases:
        cid=case[0]["id_sha256"]
        r=interpreter(case) if kind!="eager" else None
        routes[cid]=dict(interpreter=r,choice=r["choice"] if r else None)
        if routes[cid]["choice"] is None and kind!="interpreter":pending.append(case)
    proc,rows=forward(workspace,binpath,output,b,pending) if pending else (None,[])
    pairs=pair(rows)
    for m,r,_,_ in cases:
        cid=m["id_sha256"];route=routes[cid]
        route["pair"]=pairs.get(cid)
        if cid in pairs:route["choice"]=pairs[cid]["choice"]
        route["gold"]=sha(r["output"]);route["correct"]=route["choice"]==route["gold"]
    result=dict(mix=mix,arm=kind,backend=b,model_process=proc,rows=rows,routes=routes)
    (output/"result.json").write_text(js(result))

ORDER=[("admitted","interpreter",None),("mixed","interpreter",None),
       ("mixed","lazy","dory1"),("mixed","eager","dory1"),("admitted","eager","dory1"),("admitted","lazy","dory1"),
       ("admitted","lazy","inkling3"),("admitted","eager","inkling3"),("mixed","eager","inkling3"),("mixed","lazy","inkling3")]
def dirname(mix,kind,b):return "-".join([mix,kind,b or "none"])

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path);p.add_argument("--workspace",type=Path)
    p.add_argument("--binpath",type=Path);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--backend",choices=BACKENDS);p.add_argument("--prep",action="store_true")
    p.add_argument("--mix",choices=["admitted","mixed"]);p.add_argument("--arm",choices=["interpreter","eager","lazy"])
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    if a.prep:prep(a.workspace,a.output,a.backend)
    else:arm(a.source,a.workspace,a.binpath,a.output,a.mix,a.arm,a.backend)
if __name__=="__main__":main()
