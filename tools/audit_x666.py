"""Recount actual route from frozen publisher source, independent of runner."""
import hashlib
import json
import math
import sys
import time
import unicodedata
from pathlib import Path
import pyarrow.parquet as pq

ROOT=Path(__file__).resolve().parents[1]
PREV=ROOT/"runs/X664-dev-001"
SCHEDULE=("direct","routed","routed","direct")


def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text())


def tokens(s):
    return "".join(c if c.isalnum() else " " for c in unicodedata.normalize("NFKC",s).casefold()).split()


def raw_choices(raw,allowed):
    result={};load=0
    for line in raw.read_text().splitlines():
        if line.startswith("LOAD\t"):
            load+=1;assert len(line.split("\t"))==3;continue
        pid,n,native,label,cpu,wall,*z=line.split("\t")
        assert pid in allowed and pid not in result and 0<int(n)<=1024 and label in ("A","B","C","D")
        assert len(z)==6 and all(math.isfinite(float(v)) for v in [cpu,wall,*z])
        assert min(float(cpu),float(wall))>=0
        k=ord(label)-65;logits=list(map(float,z[:4]))
        assert logits[k]==max(logits)
        result[pid]=allowed[pid][k]
    assert load==1 and set(result)==set(allowed)
    return result


def audit(source,run):
    start,cpu=time.monotonic(),time.process_time()
    assert sha(source.read_bytes())=="3a719356a29b127fc54ef3c7f51a034db4bd105d5717215e8c85d2aa58d60667"
    rows=pq.read_table(source).to_pylist();assert len(rows)==1000
    ms=read(PREV/"manifest.json");assert len(ms)==24
    manifests={};lines={};bound={}
    for a,b in zip(ms[::2],ms[1::2]):
        i=a["row"];r=rows[i];assert i not in bound and i==b["row"]
        options=sorted([r[k] for k in ("correct_answer","distractor1","distractor2","distractor3")],key=lambda s:(" ".join(tokens(s)),s))
        passage=tokens(r["support"]);hits=[]
        for j,o in enumerate(options):
            needle=tokens(o)
            if any(passage[p:p+len(needle)]==needle for p in range(len(passage)-len(needle)+1)):hits.append(j)
        assert a["literal"]==b["literal"]==hits
        bound[str(i)]=(options.index(r["correct_answer"]),hits)
        for m,order in ((a,[0,1,2,3]),(b,[3,2,1,0])):
            assert m["order"]==order and m["id"] not in manifests
            clean=lambda s:" ".join(s.split())
            prompt="Use the passage to answer the question. Choose the best answer. | Passage: "+clean(r["support"])+" | Question: "+clean(r["question"])+" | "+" | ".join(f"{c}. {clean(options[j])}" for c,j in zip("ABCD",order))+" | Answer:"
            assert sha(prompt.encode())==m["prompt_sha256"]
            manifests[m["id"]]=order
            lines[m["id"]]=f'{m["id"]}\t4\t{prompt}'
    all_input=("\n".join(lines.values())+"\n").encode()
    assert sha(all_input)==(PREV/"input-sha256.txt").read_text().strip()
    old=raw_choices(PREV/"raw-1.tsv",manifests)
    link=read(run/"link.json");results=[]
    for idx,arm in enumerate(SCHEDULE):
        proc=read(run/f"process-{idx}.json");raw=run/f"raw-{idx}.tsv";choicepath=run/f"choices-{idx}.json"
        allowed={pid:o for pid,o in manifests.items() if arm=="direct" or len(bound[pid.split("-")[0]][1])!=1}
        selected=("\n".join(lines[pid] for pid in allowed)+"\n").encode()
        assert proc["input_sha256"]==sha(selected) and proc["manifest_sha256"]==sha((PREV/"manifest.json").read_bytes())
        assert proc["raw_sha256"]==sha(raw.read_bytes()) and proc["choice_sha256"]==sha(choicepath.read_bytes())
        assert proc["probe_sha256"]==link["probe_sha256"] and proc["weight_sha256"]==link["weight_sha256"] and proc["runtime_rev"]==link["runtime_rev"]
        assert proc["arm"]==arm and proc["index"]==idx and proc["exit_code"]==0
        choices=raw_choices(raw,allowed)
        same=sum(choices[k]==old[k] for k in allowed)
        picked={}
        for i,(target,hits) in bound.items():
            if arm=="routed" and len(hits)==1: picked[i]=hits[0]
            else:
                x,y=choices[i+"-0"],choices[i+"-1"]
                picked[i]=x if x==y else None
        assert read(choicepath)==picked
        metrics={k:0 for k in ("correct","wrong","hold")}
        for i,v in picked.items():metrics["hold" if v is None else "correct" if v==bound[i][0] else "wrong"]+=1
        assert len(choices)==proc["actual_forwards"]==proc["expected_forwards"]==(24 if arm=="direct" else 12)
        assert abs(proc["total_cpu_s"]-proc["parent_cpu_s"]-proc["child_cpu_s"])<1e-6
        results.append(dict(arm=arm,metrics=metrics,forwards=len(choices),same_as_x664_views=same,choices=picked,
                            total_cpu_s=proc["total_cpu_s"],total_wall_s=proc["total_wall_s"],peak_child_rss_kib=proc["peak_child_rss_kib"]))
    pairs=[]
    for d,r in ((0,1),(3,2)):
        direct,routed=results[d],results[r]
        reduction=1-routed["total_cpu_s"]/direct["total_cpu_s"]
        pairs.append(dict(direct=d,routed=r,cpu_reduction=reduction,wall_reduction=1-routed["total_wall_s"]/direct["total_wall_s"]))
    quality=all(x["metrics"]["correct"]>=10 and x["metrics"]["wrong"]==0 and x["choices"]==results[0]["choices"] and x["same_as_x664_views"]==x["forwards"] for x in results)
    qualifies=quality and sum(x["forwards"] for x in results)==72 and all(p["cpu_reduction"]>=0.25 and p["wall_reduction"]>0 for p in pairs)
    return dict(arms=results,pairs=pairs,quality=quality,qualification=qualifies,
        total_forwards=sum(x["forwards"] for x in results),audit_cpu_s=time.process_time()-cpu,audit_wall_s=time.monotonic()-start)

if __name__=="__main__":
    result=audit(Path(sys.argv[1]),Path(sys.argv[2]))
    (Path(sys.argv[2])/"audit.json").write_text(json.dumps(result,indent=2)+"\n")
