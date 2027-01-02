"""Context-only direct-proof candidate routing, with separately frozen labels."""
import hashlib
import json
import math
import resource
import subprocess
import sys
import time
from pathlib import Path
from tools.x686_entailment_proof import PINS,pairs,sha,ROSTER,norm,dot,match,lisp,digest
from tools.x271_model_probe import STATES
from tools.x674_qasc_model import sha as file_sha,write

ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/"runs/X685-dev-001/summary.json"

def rows(source):
    raw=source.read_bytes();n,g=PINS["dev"]
    if len(raw)!=n or hashlib.sha1(f"blob {n}\0".encode()+raw).hexdigest()!=g:
        raise ValueError("source identity")
    m=json.loads(MANIFEST.read_text())["manifest"]
    q=set(m["qualification"]["id_sha256"]);r=set(m["reserve"]["id_sha256"])
    if len(q)!=12 or len(r)!=19 or q&r or m["qualification"]["roster_sha256"]!=ROSTER:
        raise ValueError("cohort")
    out=[]
    for line in raw.splitlines():
        row=json.loads(line,object_pairs_hook=pairs)
        if sha(row["id"]) in q:out.append(row)
    if len(out)!=12 or digest(sorted(x["id"] for x in out))!=ROSTER:
        raise ValueError("roster")
    return out

def project(row):
    return {"id":sha(row["id"]),"leaves":row["meta"]["triples"],"target":row["hypothesis"]}

def prompts(item):
    clean=lambda x:" ".join(x.split())
    facts=" ".join(f"{k}: {clean(v)}" for k,v in sorted(item["leaves"].items()))
    text=f"Facts: {facts} Hypothesis: {clean(item['target'])} Is the hypothesis best derived in one direct inference using all supplied facts, or through intermediate conclusions? "
    opts=["One direct inference with all facts.","Multiple inference steps with intermediate conclusions."]
    return [text+f"A) {opts[i]} B) {opts[1-i]} Answer:" for i in (0,1)]

def prepare(source,local):
    items=sorted(map(project,rows(source)),key=lambda x:x["id"])
    lines=[];meta={}
    for item in items:
        for i,p in enumerate(prompts(item)):
            k=item["id"]+"-"+str(i)
            lines.append(f"{k}\t2\t{p}")
            meta[k]=sha(p)
    local.mkdir(parents=True,exist_ok=True)
    (local/"input.tsv").write_text("\n".join(lines)+"\n")
    write(local/"items.json",items)
    return items,meta

def parse(raw,meta):
    lines=raw.splitlines()
    header=lines[0].split("\t")
    if len(header)!=3 or header[0]!="LOAD" or not all(math.isfinite(float(x)) and float(x)>=0 for x in header[1:]):
        raise ValueError("load receipt")
    choices={}
    for line in lines[1:]:
        k,n,h,label,c,w,*z=line.split("\t")
        if k in choices or k not in meta or not 0<int(n)<=1024 or label not in ("A","B") or not bytes.fromhex(h) or len(z)!=9:
            raise ValueError("row")
        nums=list(map(float,[c,w]+z))
        if not all(map(math.isfinite,nums)) or min(nums[:2])<0 or float(z[ord(label)-65])!=max(map(float,z[:2])):
            raise ValueError("logits")
        choices[k] = (label=="A") == k.endswith("-0")
    if set(choices)!=set(meta):
        raise ValueError("coverage")
    return choices

def candidate(item,arm,choices=None):
    leaves=item["leaves"]
    if arm=="literal":
        selected=[k for k,v in leaves.items() if norm(v)==norm(item["target"])]
        if len(selected)!=1:return None
    else:
        if arm!="always" and not all(choices[item["id"]+"-"+str(i)] for i in (0,1)):
            return None
        selected=sorted(leaves)
    return " & ".join(selected)+" -> hypothesis;"

def execute(source,workspace,local,receipt):
    t,c=time.monotonic(),time.process_time()
    items,meta=prepare(source,local)
    family,name,rev,weight,_=STATES["dory1"]
    rt=workspace/family/"llama.cpp";model=workspace/family/name
    if file_sha(model)!=weight or subprocess.check_output(["git","-C",str(rt),"rev-parse","HEAD"],text=True).strip()!=rev:
        raise ValueError("pinned model identity")
    exe=local/"probe";lib=rt/"build/bin"
    subprocess.run(["g++","-O2","-std=c++17","-I",str(rt/"include"),"-I",str(rt/"ggml/include"),str(ROOT/"tools/x687_entailment_probe.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),"-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True,timeout=60)
    out={"input_sha256":file_sha(local/"input.tsv"),"items_sha256":file_sha(local/"items.json"),
         "prompt_hashes":meta,"model_sha256":weight,"runtime_rev":rev,"probe_sha256":file_sha(exe),
         "setup_wall_s":time.monotonic()-t,"setup_parent_cpu_s":time.process_time()-c,"arms":{}}
    for depth in (1,2):
        raw=local/f"raw-{depth}.tsv";t=time.monotonic()
        before=resource.getrusage(resource.RUSAGE_CHILDREN)
        with (local/"input.tsv").open() as stdin,raw.open("w") as stdout,(local/f"log-{depth}").open("w") as stderr:
            try:
                rc=subprocess.run([str(exe),str(model),str(depth),"24"],stdin=stdin,stdout=stdout,stderr=stderr,timeout=600,env={"PATH":"/usr/bin:/bin:/usr/local/bin","HOME":"/tmp","TMPDIR":"/tmp","LANG":"C.UTF-8"}).returncode
            except subprocess.TimeoutExpired:rc=124
        after=resource.getrusage(resource.RUSAGE_CHILDREN)
        arm={"exit_code":rc,"actual":max(0,len(raw.read_text().splitlines())-1),"raw_sha256":file_sha(raw),
             "cpu_s":after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime,"wall_s":time.monotonic()-t,
             "peak_child_rss_kib":after.ru_maxrss}
        if rc==0:
            try:arm["choices"]=parse(raw.read_text(),meta)
            except (ValueError,IndexError) as e:arm["error"]=str(e)
        out["arms"][str(depth)]=arm
        write(receipt,out)

def grade(source,local,receipt):
    frozen=json.loads(receipt.read_text())
    items,meta=prepare(source,local)
    if frozen["prompt_hashes"]!=meta or frozen["input_sha256"]!=file_sha(local/"input.tsv") or frozen["items_sha256"]!=file_sha(local/"items.json"):
        raise ValueError("input binding")
    for d,a in frozen["arms"].items():
        raw=local/f"raw-{d}.tsv"
        if file_sha(raw)!=a["raw_sha256"] or ("choices" in a and parse(raw.read_text(),meta)!=a["choices"]):
            raise ValueError("choice binding")
    # Gold access starts here, after frozen candidate choices.
    gold={sha(r["id"]):r for r in rows(source)}
    records=[]
    for item in items:
        g=gold[item["id"]];m=g["meta"];args=(item["leaves"],item["target"],m["lisp_proof"],m["hypothesis_id"],m["intermediate_conclusions"])
        if not match(g["proof"],*args):raise ValueError("reference mismatch")
        direct=match(candidate(item,"always"),*args)
        row={"id":item["id"],"reference_direct_all":direct}
        for arm in ("always","literal","1","2"):
            if arm in ("1","2") and "choices" not in frozen["arms"].get(arm,{}):
                row[arm]="unavailable";continue
            p=candidate(item,arm,frozen["arms"].get(arm,{}).get("choices"))
            row[arm]="hold" if p is None else "exact" if match(p,*args) else "unmatched"
        for arm in ("1","2"):
            choices=frozen["arms"].get(arm,{}).get("choices")
            if choices is not None:
                x,y=(choices[item["id"]+"-"+str(i)] for i in (0,1))
                row["route"+arm]="direct" if x and y else "decompose" if not x and not y else "disagree"
        records.append(row)
    counts={a:{k:sum(r[a]==k for r in records) for k in ("exact","unmatched","hold","unavailable")} for a in ("always","literal","1","2")}
    complete=all(counts[a]["unavailable"]==0 for a in ("1","2"))
    qualify={a:complete and counts[a]["exact"]>=5 and counts[a]["unmatched"]==0 and counts[a]["exact"]>counts["literal"]["exact"] for a in ("1","2")}
    def cost(a):return frozen["arms"][a]["cpu_s"]/max(1,counts[a]["exact"])
    prefer2=qualify["2"] and counts["2"]["exact"]>counts["1"]["exact"] and cost("2")<=cost("1")
    routing={a:{"agreement":sum(r.get("route"+a) in ("direct","decompose") for r in records),
                "correct":sum(r.get("route"+a)==("direct" if r["reference_direct_all"] else "decompose") for r in records),
                "disagree":sum(r.get("route"+a)=="disagree" for r in records)}
             for a in ("1","2")}
    return {"rows":records,"counts":counts,"routing":routing,"qualify":qualify,"prefer2":prefer2,"complete":complete,"reserve_outputs_selected":0,
            "reference_direct_count":sum(r["reference_direct_all"] for r in records),
            "model_cpu_per_exact":{a:cost(a) if counts[a]["exact"] else None for a in ("1","2")}}

if __name__=="__main__":
    stage,*args=sys.argv[1:]
    if stage=="execute":execute(*map(Path,args))
    elif stage=="grade":print(json.dumps(grade(*map(Path,args)),sort_keys=True))
    else:raise ValueError("stage")
