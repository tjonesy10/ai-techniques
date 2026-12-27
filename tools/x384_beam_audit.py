"""Independent coordinate/byte recount; doesn't import scorer or train on target probes."""
import ast, copy, hashlib, json, sys, time, resource
from collections import Counter, defaultdict
from pathlib import Path
import pyarrow.parquet as pq
ARMS=("flat32","density32")
def flatten(v):
    todo=[v]; values=[]
    while todo:
        x=todo.pop()
        if type(x) is int: values.append(x)
        elif type(x) is list: todo.extend(x)
        elif type(x) is dict: todo.extend(x.values())
        else: return None
    return set(values)
def references(probe,universe,duplicate):
    if "source_chat_ids" not in probe:return set(),"missing"
    g=flatten(probe["source_chat_ids"])
    if g is None:return set(),"malformed"
    if not g:return set(),"empty"
    if any(i not in universe or i in duplicate for i in g):return set(),"unresolved"
    return g,"valid"

def audit(m,source_path,report):
    file=pq.ParquetFile(source_path); total_rows=file.metadata.num_rows;assert total_rows==m["expected_rows"]
    source_by_row={}; expected={}
    for n,batch in enumerate(file.iter_batches(batch_size=1,columns=["conversation_id","chat","probing_questions"])):
        if n in m["excluded_row_indices"]:continue
        b=batch.to_pylist()[0]; ts=[t for group in b["chat"] for t in group]
        counts=Counter(t["id"] for t in ts); duplicated={k for k,v in counts.items() if v>1}
        sizes={t["id"]:len(t["content"].encode("utf8")) for t in ts}
        source_by_row[n]=(sizes,duplicated,{t["id"]:i for i,t in enumerate(ts)},{t["id"]:{k:t[k] for k in ("id","role","time_anchor","content")} for t in ts})
        src=dict(row=n,conversation_id=b["conversation_id"],turns=len(ts),source_bytes=sum(len(t["content"].encode("utf8")) for t in ts),duplicate_ids=len(duplicated))
        if src not in report["source"]:raise ValueError("wrong source summary")
        for cat,probes in ast.literal_eval(b["probing_questions"]).items():
            for j,p in enumerate(probes):expected[n,cat,j]=references(p,set(sizes),duplicated)
    if len(report["source"])!=len(source_by_row):raise ValueError("source membership")
    seen=set(); results=defaultdict(Counter)
    for r in report["rows"]:
        key=(r["row"],r["category"],r["probe"]); arm=r["arm"]
        if arm not in ARMS or key not in expected or (key,arm) in seen:raise ValueError("bad membership")
        seen.add((key,arm)); gold,status=expected[key];sizes,duplicate,position,packets=source_by_row[key[0]]
        picked=r["selected"]
        if any(type(i) is not int or i not in sizes or i in duplicate for i in picked) or len(picked)!=len(set(picked)) or len(picked)>(8 if arm=="flat8" else 32):raise ValueError("invalid turn selection")
        if picked!=sorted(picked,key=position.__getitem__):raise ValueError("nonchronological output")
        used=sum(sizes[i] for i in picked); hits=len(set(picked)&gold)
        serialized=len(json.dumps([packets[i] for i in picked],ensure_ascii=False,separators=(",",":")).encode("utf-8"))
        if used>16384 or used!=r["bytes"] or hits!=r["hits"] or len(gold)!=r["ref_count"] or status!=r["ref_status"]:raise ValueError("incorrect receipt")
        for scope in ("all",key[1]):
            mtr=results[(arm,scope)];mtr["queries"]+=1;mtr["bytes"]+=used;mtr["turns"]+=len(picked);mtr["serialized_bytes"]+=serialized;mtr["serialized_over_limit"]+=serialized>16384;mtr[status]+=1
            if status=="valid":
                mtr["complete"]+=hits==len(gold);mtr["hits"]+=hits;mtr["references"]+=len(gold)
                mtr["cannot_fit"]+=len(gold)>(8 if arm=="flat8" else 32) or sum(sizes[i] for i in gold)>16384
    if len(seen)!=len(expected)*len(ARMS):raise ValueError("incomplete coverage")
    return {arm:{scope:dict(results[arm,scope]) for a,scope in results if a==arm} for arm in ARMS}

def main():
    start=time.process_time()
    m=json.loads(Path(sys.argv[1]).read_text()); p=Path(sys.argv[2])
    assert p.stat().st_size==m["bytes"] and hashlib.sha256(p.read_bytes()).hexdigest()==m["sha256"]
    report=json.loads(Path(sys.argv[3]).read_text()); result=audit(m,p,report)
    corruptions={}
    for kind in ("bytes","id","order"):
        bad=copy.deepcopy(report)
        row=next(r for r in bad["rows"] if len(r["selected"])>=2)
        if kind=="bytes":row["bytes"]+=1
        if kind=="id":row["selected"][0]=-10**12
        if kind=="order":row["selected"][0],row["selected"][1]=row["selected"][1],row["selected"][0]
        try:audit(m,p,bad)
        except ValueError:corruptions[kind]=True
        else:corruptions[kind]=False
    x=result["density32"]["all"]; b=result["flat32"]["all"]
    gates=dict(complete_gain=(x["complete"]-b["complete"])*20>=b["valid"],
               recall=x["hits"]*b["references"]>=b["hits"]*x["references"],
               content_bytes=4*x["bytes"]<=3*b["bytes"],
               serialized_bytes=20*x["serialized_bytes"]<=17*b["serialized_bytes"],
               cpu=report["cpu_seconds"]["density32"]<=1.25*report["cpu_seconds"]["flat32"],
               receipt=True,corruption=all(corruptions.values()))
    raw=dict(result=result,source_rows=len(report["source"]),receipts=len(report["rows"]),gates=gates,corruptions=corruptions,gates_pass=all(gates.values()),
             cpu_seconds=report["cpu_seconds"],scorer_wall_seconds=report["wall_seconds"],scorer_rss_kib=report["max_rss_kib"],
             audit_seconds=time.process_time()-start,audit_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
             total_source_bytes=sum(r["source_bytes"] for r in report["source"]))
    Path(sys.argv[4]).write_text(json.dumps(raw,indent=2)+"\n");print(json.dumps({**{k:v for k,v in raw.items() if k!="result"},"aggregate":{a:result[a]["all"] for a in ARMS}}))
if __name__=="__main__":main()
