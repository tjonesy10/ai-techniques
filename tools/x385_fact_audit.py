"""Independent reference answer scoring and source coordinate/recency verification."""
import collections, json, re, resource, sys, time, unicodedata
from pathlib import Path
import pyarrow.parquet as pq

def norm(s):
    return " ".join(unicodedata.normalize("NFKC",s).casefold().split())
def check(obj,p,lines,latest):
    if not obj: return True
    if not p or not isinstance(obj["id"],int) or not 0<=obj["id"]<len(lines): return False
    t=lines[obj["id"]]
    if t!=obj["fact"] or not t.startswith(p) or t[len(p):-1]!=obj["answer"] or not t.endswith("."): return False
    if len(json.dumps(obj,ensure_ascii=False,separators=(",",":")).encode())>512:return False
    return not any(v.startswith(p) for v in (lines[obj["id"]+1:] if latest else lines[:obj["id"]]))
def main(path,report,out):
    started=time.process_time(); data=pq.read_table(path).to_pylist()
    r=json.loads(Path(report).read_text())
    counts=collections.defaultdict(collections.Counter); valid=0; errors=[]; corruption={}
    lines={i:[x.partition(". ")[2] for x in data[i]["context"].splitlines()[1:] if x] for i in (5,6,7)}
    seen=set(data[4]["questions"]); expected=set(); excluded=[]
    for i in (5,6,7):
        for j,q in enumerate(data[i]["questions"]):
            if q in seen:excluded.append([i,j])
            else:expected.add((i,j))
        seen.update(data[i]["questions"])
    seen_receipts=set(); arms=collections.defaultdict(dict)
    for x in r["receipts"]:
        i,j,arm=x["row"],x["query"],x["arm"]; key=(i,j,arm)
        assert (i,j) in expected and key not in seen_receipts
        seen_receipts.add(key); obj=x["packet"]; p=x["prefix"]; ls=lines[i]
        c=counts[arm]; c["queries"]+=1; c["proposed"]+=obj is not None
        if obj:
            c["bytes"]+=len(json.dumps(obj,ensure_ascii=False,separators=(",",":")).encode())
            c["correct"]+=norm(obj["answer"]) in {norm(a) for a in data[i]["answers"][j]}
            ok=check(obj,p,ls,arm!="first")
            if not ok: errors.append(list(key))
            else:valid+=1
            if arm=="projection" and ok and not corruption:
                bad=dict(obj,answer=obj["answer"]+" wrong")
                wrong_id=dict(obj,id=-1)
                earlier=next((k for k,v in enumerate(ls[:obj["id"]]) if v.startswith(p)),None)
                if earlier is not None:
                    stale={"id":earlier,"fact":ls[earlier],"answer":ls[earlier][len(p):-1]}
                    corruption={"wrong_answer":not check(bad,p,ls,True),"wrong_id":not check(wrong_id,p,ls,True),"stale":not check(stale,p,ls,True)}
        else: c["bytes"]+=4 # JSON null
        arms[i,j][arm]=obj
    assert r["excluded"]==excluded and seen_receipts=={(i,j,a) for i,j in expected for a in ("first","reverse","projection")}
    agreements=sum(a["reverse"]==a["projection"] for a in arms.values())
    n=len(expected); p=counts["projection"]; b=counts["reverse"]; f=counts["first"]
    gates={"accuracy":p["correct"]/n>=.80,"improvement":p["correct"]-f["correct"]>=.20*n,"equivalence":agreements==n,"cpu":r["cpu"]["projection"]<=r["cpu"]["reverse"],"packets":not errors,"corruptions":len(corruption)==3 and all(corruption.values())}
    Path(out).write_text(json.dumps(dict(counts=counts,excluded=excluded,queries=n,agreements=agreements,verified_packets=valid,errors=errors,corruption=corruption,gates=gates,cpu=r["cpu"],setup=r["setup"],scorer_RSS_kib=r["rss_kib"],audit_RSS_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,audit_cpu_seconds=time.process_time()-started),indent=2))
if __name__=="__main__":main(*sys.argv[1:])
