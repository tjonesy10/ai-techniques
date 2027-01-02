"""Qualification-only, oracle-assisted evidence packet discrimination."""
import json, re, sys, subprocess, resource, time, math
from pathlib import Path
from tools.x656_timeqa_admission import sha
from tools.x659_timeqa_blind import run
from tools.x661_timeqa_compatible import run as alignment
from tools.x596_dory_proposals import WEIGHT,REV,digest
from tools.x655_revision_proposals import write

def rank(question,text):
    q=set(re.findall(r"\w+",question.casefold()))
    t=set(re.findall(r"\w+",text.casefold()))
    return len(q&t),len(set(re.findall(r"\b\d{4}\b",question))&set(re.findall(r"\b\d{4}\b",text)))
def packets(context,question,support):
    sentences=re.split(r"(?<=[.!?])\s+",context)
    n=len(support)
    def content(indices):return " ".join(" ".join(sentences[i-1].split()) for i in indices)
    candidates=[tuple(range(i,i+n)) for i in range(1,len(sentences)-n+2) if not set(range(i,i+n))&set(support)]
    candidates.sort(key=lambda ids:(*[-x for x in rank(question,content(ids))],ids[0]))
    result=[tuple(support)]
    for ids in candidates:
        if content(ids) not in [content(k) for k in result]:result.append(ids)
        if len(result)==4:break
    if len(result)!=4:raise ValueError("insufficient distinct packets")
    return [(i,content(i)) for i in result]
def prepare(root,out):
    panel=json.loads(Path("runs/X658-dev-001/panel.json").read_text())
    blind=json.loads(Path("runs/X659-dev-001/blind-decisions.json").read_text())
    original=json.loads(Path("runs/X661-dev-001/alignment.json").read_text())
    if alignment(root,panel,blind)!=original:raise ValueError("alignment")
    out.mkdir(parents=True,exist_ok=True)
    rows=[];lines=[];held=[]
    for i,(item,b,a) in enumerate(zip(run(root,panel),blind,original["rows"])):
        if a["classification"]!="aligned":
            held.append(dict(row=i,reason=a["classification"]))
            continue
        q=" ".join(item["question"].split())
        p=packets(item["context"],q,b["sentence_indices"])
        scores=[rank(q,t) for _,t in p]
        best=max(scores);lexical=scores.index(best) if scores.count(best)==1 else None
        for v in (0,1):
            shift=(i+2*v)%4;order=list(range(shift,4))+list(range(shift))
            prompt="Select the passage packet that best supports answering the question. Question: "+q+" "+ " ".join(f"{l}: {p[j][1]}" for l,j in zip("ABCD",order))+" Answer:"
            pid=f"{i}-{v}"
            rows.append(dict(id=pid,row=i,view=v,order=order,lexical=lexical,prompt_sha256=sha(prompt.encode()),packets=[dict(indices=ix,sha256=sha(t.encode())) for ix,t in p]))
            lines.append(pid+"\t4\t"+prompt)
    if len(rows)!=10 or len(held)!=7:raise ValueError("panel counts")
    (out/"inputs.tsv").write_text("\n".join(lines)+"\n")
    write(out/"manifest.json",dict(rows=rows,holds=held,inputs_sha256=digest(out/"inputs.tsv")))
def precheck_counts(raw):
    counts={}
    for line in raw.splitlines():
        if line.startswith(b"X333_PRECHECK\t"):
            _,pid,n=line.decode("ascii").split("\t")
            if pid in counts:raise ValueError("duplicate token count")
            counts[pid]=int(n)
    return counts
def execute(out,workspace):
    model=workspace/"dory/dory-q4.gguf"; runtime=workspace/"dory/llama.cpp"; lib=runtime/"build/bin"
    assert digest(model)==WEIGHT and subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()==REV
    exe=out/"probe";t=time.monotonic()
    subprocess.run(["g++","-O2","-std=c++17","-I",str(runtime/"include"),"-I",str(runtime/"ggml/include"),"tools/x662_evidence_probe.cpp","-L",str(lib),"-Wl,-rpath,"+str(lib),"-lllama","-lggml","-lggml-base","-pthread","-o",str(exe)],check=True)
    link=time.monotonic()-t
    def invoke(name,args,inp,budget,timeout):
        start=time.monotonic();b=resource.getrusage(resource.RUSAGE_CHILDREN)
        raw=out/f"raw-{name}.tsv";log=out/f"log-{name}.txt"
        with inp.open() as stdin,raw.open("w") as stdout,log.open("w") as stderr:
            try:rc=subprocess.run([str(exe),str(model),*args],stdin=stdin,stdout=stdout,stderr=stderr,timeout=timeout,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CPU,(budget,budget))).returncode
            except subprocess.TimeoutExpired:rc=124
        e=resource.getrusage(resource.RUSAGE_CHILDREN)
        proc=dict(exit_code=rc,cpu_s=e.ru_utime+e.ru_stime-b.ru_utime-b.ru_stime,wall_s=time.monotonic()-start,peak_child_rss_kib=e.ru_maxrss,raw_sha256=digest(raw),input_sha256=digest(inp),weight_sha256=WEIGHT,runtime_rev=REV,probe_sha256=digest(exe),link_wall_s=link)
        write(out/f"process-{name}.json",proc);return proc
    m=json.loads((out/"manifest.json").read_text());assert m["inputs_sha256"]==digest(out/"inputs.tsv")
    pre=invoke("pre",["1","precheck"],out/"inputs.tsv",120,120)
    counts=precheck_counts((out/"log-pre.txt").read_bytes())
    assert pre["exit_code"]==0 and set(counts)=={r["id"] for r in m["rows"]}
    eligible={r["id"] for r in m["rows"] if all(0<counts[s["id"]]<=1024 for s in m["rows"] if s["row"]==r["row"])}
    write(out/"qualification.json",dict(counts=counts,eligible=sorted(eligible)))
    inp=out/"eligible.tsv";inp.write_text("".join(l+"\n" for l in (out/"inputs.tsv").read_text().splitlines() if l.split("\t")[0] in eligible))
    spent=0
    for depth in (1,2):
        if not eligible or spent>=6000:break
        p=invoke(str(depth),[str(depth)],inp,max(1,int(6000-spent)),600);spent+=p["cpu_s"]
def score(out):
    m=json.loads((out/"manifest.json").read_text());q=json.loads((out/"qualification.json").read_text())
    ids={r["id"]:r for r in m["rows"]}
    report=dict(holds=m["holds"],counts=q["counts"],lexical_both=sum(r["lexical"]==0 for r in ids.values() if r["view"]==0),first_both=0,arms={})
    for depth in (1,2):
        pred={};procpath=out/f"process-{depth}.json"
        proc=json.loads(procpath.read_text()) if procpath.exists() else None
        if proc:
            raw=out/f"raw-{depth}.tsv";assert proc["raw_sha256"]==digest(raw)
            for line in raw.read_text().splitlines():
                if line.startswith("LOAD\t"):continue
                pid,n,native,choice,cpu,wall,*z=line.split("\t")
                assert pid in q["eligible"] and pid not in pred and int(n)==q["counts"][pid] and len(z)==6
                z=list(map(float,z));assert all(map(math.isfinite,z)) and choice in "ABCD" and z["ABCD".index(choice)]==max(z[:4])
                pred[pid]=ids[pid]["order"]["ABCD".index(choice)]
            if proc["exit_code"]==0:assert set(pred)==set(q["eligible"])
        report["arms"][str(depth)]=dict(completed=len(pred),correct_views=sum(v==0 for v in pred.values()),both_correct=sum(all(pred.get(s["id"])==0 for s in ids.values() if s["row"]==r["row"]) for r in ids.values() if r["view"]==0),pred=pred,process=proc)
    write(out/"score.json",report)
if __name__=="__main__":
    op=sys.argv[1];out=Path(sys.argv[2])
    if op=="prepare":prepare(Path(sys.argv[3]),out)
    elif op=="execute":execute(out,Path(sys.argv[3]))
    else:score(out)
