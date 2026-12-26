"""Pinned external OpenBookQA evidence-context comparison, with local CPU models."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import resource
import subprocess
import sys
import time
from tools.x271_model_probe import STATES, ROOT

SOURCE_REV="388097ea7776314e93a529163e0fea805b8a6454"
SHA={
 "additional-test":"33b318ea8e2354484868bc601c1b30a58149e9deb93162ff422bb8de980c7105",
 "additional-train":"d16d719e87efb86ed0a2ac4c8cdf380f7bfb94b602088393674c0a64ce9ed3d3",
 "main-test":"cd5483e366daa230c1c87bbdc512d8b7229f14f6dd04d19fc8b1a3855aaaa8a3"}
SALT="x272-obqa-first-24-v1:"
ARMS=("direct","bm25","oracle","control")
def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()
def normalized(s):
    return " ".join(s.split()).casefold()
def words(s):
    return re.findall(r"[a-z0-9]+",s.casefold())
def read(src,name,columns):
    import pyarrow.parquet as pq
    p=src/(name+".parquet")
    if hashlib.sha256(p.read_bytes()).hexdigest()!=SHA[name]:
        raise ValueError("source hash mismatch "+name)
    return pq.read_table(p,columns=columns).to_pylist()
def options(row):
    c=row["choices"]; assert len(c["label"])==len(c["text"])==4
    d=dict(zip(c["label"],c["text"]))
    assert set(d)==set("ABCD")
    return " ".join(f"{key}) {d[key]}" for key in "ABCD")

class BM25:
    def __init__(self, corpus):
        self.corpus=sorted(corpus)
        self.counts=[Counter(words(f)) for f in self.corpus]
        self.lens=[sum(c.values()) for c in self.counts]
        self.avg=sum(self.lens)/len(self.lens)
        df=Counter(t for c in self.counts for t in c)
        self.idf={t:math.log(1+(len(self.corpus)-n+.5)/(n+.5)) for t,n in df.items()}
    def retrieve(self,query):
        q=set(words(query))
        def score(i):
            c=self.counts[i]; norm=1.2*(.25+.75*self.lens[i]/self.avg)
            return sum(self.idf.get(t,0)*c[t]*2.2/(c[t]+norm) for t in sorted(q) if c[t])
        i=max(range(len(self.corpus)),key=score)
        return self.corpus[i]

def prepare(src,out):
    t=time.process_time()
    rows=read(src,"additional-test",["id","question_stem","choices","fact1"])
    train=read(src,"additional-train",["fact1"])
    assert len(rows)==500 and len({r["id"] for r in rows})==500 and len(train)==4957
    pool={normalized(r["fact1"]) for r in train if r["fact1"].strip()}
    index=BM25(pool); setup_cpu=time.process_time()-t
    selected=sorted(rows,key=lambda r:digest(SALT+r["id"]))[:24]
    manifests=[]; inputs=[]
    for i,r in enumerate(selected):
        question=" ".join(r["question_stem"].split())+" "+" ".join(options(r).split())
        oracle=normalized(r["fact1"])
        assert oracle
        t=time.process_time(); retrieved=index.retrieve(question); retrieval_cpu=time.process_time()-t
        # Length-matched nonidentical fact, not guaranteed semantically irrelevant.
        control=min((f for f in pool if f!=oracle),
            key=lambda f:(abs(len(words(f))-len(words(oracle))),digest(r["id"]+":"+f)))
        evidence={"direct":"","bm25":retrieved,"oracle":oracle,"control":control}
        arms=ARMS[i%4:]+ARMS[:i%4]
        for arm in arms:
            inp=("Fact: "+evidence[arm]+" " if arm!="direct" else "")+question+" Answer:"
            key=f"{i:02d}-{arm}"
            inputs.append(key+"\t"+inp)
            manifests.append({"key":key,"source_id":r["id"],"prompt_sha256":digest(inp),
                "fact_sha256":digest(evidence[arm]),"oracle_sha256":digest(oracle),
                "oracle_in_train":oracle in pool,"fact_words":len(words(evidence[arm])),
                "retrieval_cpu_s":retrieval_cpu if arm=="bm25" else 0})
    out.mkdir(parents=True,exist_ok=True)
    (out/"inputs.tsv").write_text("\n".join(inputs)+"\n")
    (out/"manifest.json").write_text(json.dumps({"source_revision":SOURCE_REV,"facts":len(pool),
        "index_setup_cpu_s":setup_cpu,"rows":manifests},indent=2)+"\n")
def run(workspace,out,backend):
    family,filename,rev,sha,loops=STATES[backend]
    runtime=workspace/family/"llama.cpp"; weights=workspace/family/filename
    if subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()!=rev:
        raise ValueError("runtime mismatch")
    with weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=sha: raise ValueError("weight mismatch")
    lib=runtime/"build/bin"; exe=out/(backend+".bin")
    subprocess.run(["g++","-O2","-std=c++17","-I",str(runtime/"include"),"-I",str(runtime/"ggml/include"),
        str(ROOT/"tools/model_probe.cpp"),"-L",str(lib),"-Wl,-rpath,"+str(lib),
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
    print(backend,p.stdout,p.stderr,flush=True)
    return p.returncode
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True); p.add_argument("--output",type=Path,required=True)
    p.add_argument("--workspace",type=Path,required=True)
    a=p.parse_args(); prepare(a.source,a.output)
    for backend in ("dory1","inkling3"):
        print("exit",run(a.workspace,a.output,backend),flush=True)
if __name__=="__main__":
    main()
