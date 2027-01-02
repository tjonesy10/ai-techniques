"""Source-local SciQ support routing; no source passages in public receipts."""
import hashlib
import json
import math
import re
import resource
import subprocess
import sys
import time
import unicodedata
from pathlib import Path
from tools.x271_model_probe import STATES

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://huggingface.co/datasets/allenai/sciq/resolve/2c94ad3e1aafab77146f384e23536f97a4849815/data/test-00000-of-00001.parquet"
SHA = "3a719356a29b127fc54ef3c7f51a034db4bd105d5717215e8c85d2aa58d60667"

def sha(b):
    return hashlib.sha256(b).hexdigest()

def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def write(p, v):
    p.write_text(json.dumps(v, indent=2, sort_keys=True, allow_nan=False)+"\n")

def words(s):
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", s).casefold())

def norm(s):
    return " ".join(words(s))

def canonical(q, s, opts):
    return sha(json.dumps([norm(q),norm(s),sorted(map(norm,opts))], ensure_ascii=False).encode())

def matches(s, opts):
    text = " "+norm(s)+" "
    return [i for i,o in enumerate(opts) if norm(o) and " "+norm(o)+" " in text]

def fields(r):
    q, s = r["question"], r["support"]
    opts = sorted([r["correct_answer"],r["distractor1"],r["distractor2"],r["distractor3"]],key=lambda x:(norm(x),x))
    if not norm(q) or not norm(s) or len(q)+len(s)>1800 or sum(map(len,opts))>300:
        return None
    if len(set(map(norm,opts)))!=4 or not all(map(norm,opts)):
        return None
    return q,s,opts

def select(rows):
    eligible=[]
    for i,r in enumerate(rows):
        f=fields(r)
        if f:
            q,s,opts=f
            m=matches(s,opts)
            eligible.append((canonical(q,s,opts),i,q,s,opts,m))
    picked=[]; qs=set(); ss=set(); counts=[0,0]
    for key,i,q,s,opts,m in sorted(eligible):
        group=int(len(m)==1)
        if counts[group]>=6 or norm(q) in qs or norm(s) in ss: continue
        counts[group]+=1;qs.add(norm(q));ss.add(norm(s))
        picked.append((key,i,q,s,opts,m))
    if counts!=[6,6]: raise ValueError("insufficient distinct source rows")
    return picked

def prompt(q,s,opts,order):
    clean=lambda x:" ".join(x.split())
    return "Use the passage to answer the question. Choose the best answer.\nPassage: "+clean(s)+"\nQuestion: "+clean(q)+"\n"+"\n".join(f"{l}. {clean(opts[i])}" for l,i in zip("ABCD",order))+"\nAnswer:"

def read_rows(source):
    import pyarrow.parquet as pq
    if source.stat().st_size!=342808 or digest(source)!=SHA:
        raise ValueError("source identity")
    rows=pq.read_table(source).to_pylist()
    if len(rows)!=1000: raise ValueError("source shape")
    return rows

def prepare(source,out):
    out.mkdir(parents=True,exist_ok=True)
    ms=[];lines=[]
    for key,i,q,s,opts,m in select(read_rows(source)):
        for rev in (False,True):
            order=list(range(4))[::-1 if rev else 1]
            p=prompt(q,s,opts,order).replace("\n"," | ")
            pid=f"{i}-{int(rev)}"
            lines.append(f"{pid}\t4\t{p}")
            ms.append(dict(id=pid,row=i,content_sha256=key,prompt_sha256=sha(p.encode()),order=order,literal=m))
    (out/"inputs.tsv").write_text("\n".join(lines)+"\n")
    write(out/"manifest.json",ms)

def execute(out,workspace):
    family,name,revision,weight,_=STATES["dory1"]
    rt=workspace/family/"llama.cpp"; model=workspace/family/name
    if digest(model)!=weight or subprocess.check_output(["git","-C",str(rt),"rev-parse","HEAD"],text=True).strip()!=revision:
        raise ValueError("model/runtime identity")
    inp=out/"inputs.tsv"; exe=out/"probe"; lib=rt/"build/bin"
    start=time.monotonic()
    subprocess.run(["g++","-O2","-std=c++17","-I",str(rt/"include"),"-I",str(rt/"ggml/include"),str(ROOT/"tools/x655_revision_probe.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),"-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True)
    link=time.monotonic()-start
    for depth in (1,2):
        raw=out/f"raw-{depth}.tsv"; b=resource.getrusage(resource.RUSAGE_CHILDREN);t=time.monotonic()
        with inp.open() as stdin,raw.open("w") as stdout,(out/f"log-{depth}.txt").open("w") as stderr:
            try:
                rc=subprocess.run([str(exe),str(model),str(depth)],stdin=stdin,stdout=stdout,stderr=stderr,timeout=300,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CPU,(1800,1800)),env={"PATH":"/usr/bin:/bin:/usr/local/bin","HOME":"/tmp","TMPDIR":"/tmp","LANG":"C.UTF-8"}).returncode
            except subprocess.TimeoutExpired: rc=124
        a=resource.getrusage(resource.RUSAGE_CHILDREN)
        write(out/f"process-{depth}.json",dict(depth=depth,exit_code=rc,cpu_s=a.ru_utime+a.ru_stime-b.ru_utime-b.ru_stime,wall_s=time.monotonic()-t,peak_child_rss_kib=a.ru_maxrss,link_wall_s=link,raw_sha256=digest(raw),input_sha256=digest(inp),probe_sha256=digest(exe),weight_sha256=weight,runtime_rev=revision))

def parse(raw,mp):
    pred={}; load=None
    for line in raw.splitlines():
        if line.startswith("LOAD\t"):
            if load is not None: raise ValueError("duplicate load")
            load=list(map(float,line.split("\t")[1:])); continue
        pid,n,native,choice,cpu,wall,*z=line.split("\t")
        z=list(map(float,z));cpu=float(cpu);wall=float(wall)
        if pid not in mp or pid in pred or choice not in "ABCD" or len(z)!=6 or z["ABCD".index(choice)]!=max(z[:4]) or not 0<int(n)<=1024 or not all(map(math.isfinite,z+[cpu,wall])) or min(cpu,wall)<0:
            raise ValueError("prediction contract")
        pred[pid]=dict(option=mp[pid]["order"]["ABCD".index(choice)],cpu_s=cpu,wall_s=wall,tokens=int(n),raw_sha256=sha(bytes.fromhex(native)))
    return pred,load

def grade(choices,target):
    choice=choices[0] if len(choices)==2 and None not in choices and choices[0]==choices[1] else None
    return "hold" if choice is None else "correct" if target==choice else "wrong"

def score(source,out):
    rows=read_rows(source);ms=json.loads((out/"manifest.json").read_text())
    # Independently reconstruct complete frozen input and manifest.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);prepare(source,p)
        if any((p/f).read_bytes()!=(out/f).read_bytes() for f in ("manifest.json","inputs.tsv")):
            raise ValueError("input replay")
    mp={m["id"]:m for m in ms}; result={}
    for depth in (1,2):
        raw=out/f"raw-{depth}.tsv";proc=json.loads((out/f"process-{depth}.json").read_text())
        if proc["raw_sha256"]!=digest(raw) or proc["input_sha256"]!=digest(out/"inputs.tsv") or (proc["runtime_rev"],proc["weight_sha256"])!=STATES["dory1"][2:4] or proc["depth"]!=depth: raise ValueError("receipt")
        pred,load=parse(raw.read_text(),mp)
        if proc["exit_code"]==0 and len(pred)!=24: raise ValueError("incomplete")
        grades=[]
        for first in ms[::2]:
            i=first["row"]; ids=[f"{i}-0",f"{i}-1"]; opts=fields(rows[i])[2]; target=opts.index(rows[i]["correct_answer"])
            ps=[pred.get(x,{}) for x in ids]; choices=[p.get("option") for p in ps]
            unique=len(first["literal"])==1; literal=first["literal"] if unique else []
            direct=grade(choices,target); route=grade(literal*2 if unique else choices,target)
            grades.append(dict(row=i,target_index=target,choice_indexes=choices,literal=grade(literal*2,target),direct=direct,route=route,group="unique" if unique else "other",cpu_s=sum(p.get("cpu_s",0) for p in ps),tokens=[p.get("tokens") for p in ps]))
        def count(arm,group=None):
            return {k:sum(r[arm]==k and (not group or r["group"]==group) for r in grades) for k in ("correct","wrong","hold")}
        total=sum(r["cpu_s"] for r in grades); routed=sum(r["cpu_s"] for r in grades if r["group"]=="other")
        result[str(depth)]=dict(actual_forwards=len(pred),load=load,process=proc,grades=grades,direct=count("direct"),route=count("route"),literal=count("literal"),groups={g:{arm:count(arm,g) for arm in ("direct","route","literal")} for g in ("unique","other")},forward_cpu=total,routed_cpu_estimate=routed,qualifies=proc["exit_code"]==0 and len(pred)==24 and count("route")["correct"]>=10 and count("route")["wrong"]==0 and routed<total)
    write(out/"score.json",result)

if __name__=="__main__":
    op=sys.argv[1]
    if op=="prepare": prepare(Path(sys.argv[2]),Path(sys.argv[3]))
    elif op=="execute":execute(Path(sys.argv[2]),Path(sys.argv[3]))
    elif op=="score":score(Path(sys.argv[2]),Path(sys.argv[3]))
    else:raise ValueError(op)
