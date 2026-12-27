"""Whole-turn evidence packing, query-only ranked candidates (no gold in selector)."""
import ast,hashlib,json,math,resource,sys,time
from collections import Counter,defaultdict
from pathlib import Path
import pyarrow.parquet as pq
from tools.x382_beam_retrieval import Index,tokens,rank,reference

ARMS=("flat8","flat32","density32","diverse32")
LIMIT=16384
def select(arm,index,query,docs,turns,sizes,groups,duplicates):
    scores=index.scores(query)
    if arm in ("flat8","flat32"):
        order=rank(scores)
    else:
        density=[s/math.sqrt(max(128,n)) for s,n in zip(scores,sizes)]
        order=rank(density)
    picked=[]; used=0; maxturns=8 if arm=="flat8" else 32
    if arm=="diverse32":
        order=[i for i in order if scores[i]>0 and turns[i]["id"] not in duplicates][:128]
        q=set(query); terms={i:set(docs[i])&q for i in order}
        weights={w:math.log(1+(index.n-len(index.post.get(w,[]))+.5)/(len(index.post.get(w,[]))+.5)) for w in q}
        mass={i:sum(weights[w] for w in sorted(terms[i])) for i in order}
        covered=set(); counts=Counter()
        while len(picked)<maxturns:
            order=[i for i in order if sizes[i]+used<=LIMIT]
            if not order:break
            def priority(i):
                novel=sum(weights[w] for w in sorted(terms[i]-covered))/mass[i] if mass[i] else 0
                return density[i]*(.5+.5*novel)/(1+.25*counts[groups[i]])
            i=min(order,key=lambda i:(-priority(i),i))
            order.remove(i);picked.append(i);used+=sizes[i];covered.update(terms[i]);counts[groups[i]]+=1
    else:
        for i in order:
            if turns[i]["id"] not in duplicates and used+sizes[i]<=LIMIT:
                picked.append(i);used+=sizes[i]
            if len(picked)>=maxturns:break
    return [turns[i]["id"] for i in sorted(picked)],used

def main():
    m=json.loads(Path(sys.argv[1]).read_text()); p=Path(sys.argv[2])
    assert p.stat().st_size==m["bytes"] and hashlib.sha256(p.read_bytes()).hexdigest()==m["sha256"]
    start=time.time(); cpu=defaultdict(float); rows=[]; source=[]
    pf=pq.ParquetFile(p);assert pf.metadata.num_rows==m["expected_rows"]
    for n,b in enumerate(pf.iter_batches(batch_size=1,columns=["conversation_id","chat","probing_questions"])):
        r=b.to_pylist()[0]; turns=[t for group in r["chat"] for t in group]
        groups=[i for i,g in enumerate(r["chat"]) for _ in g]
        sizes=[len(t["content"].encode()) for t in turns]
        mult=Counter(t["id"] for t in turns); dup={i for i,v in mult.items() if v>1}
        source.append(dict(row=n,conversation_id=r["conversation_id"],turns=len(turns),source_bytes=sum(sizes),duplicate_ids=len(dup)))
        qs=[(cat,j,p) for cat,ps in ast.literal_eval(r["probing_questions"]).items() for j,p in enumerate(ps)]
        for arm in ARMS:
            t0=time.process_time(); docs=[tokens(t["content"]) for t in turns]; index=Index(docs)
            for cat,j,p in qs:
                picked,used=select(arm,index,tokens(p["question"]),docs,turns,sizes,groups,dup)
                gold,status=reference(p,set(mult),dup)
                rows.append(dict(row=n,category=cat,probe=j,arm=arm,selected=picked,bytes=used,ref_status=status,ref_count=len(gold or ()),hits=len(set(picked)&(gold or set()))))
            cpu[arm]+=time.process_time()-t0
    Path(sys.argv[3]).write_text(json.dumps(dict(source=source,rows=rows,cpu_seconds=dict(cpu),wall_seconds=time.time()-start,max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),separators=(",",":"))+"\n")
if __name__=="__main__":main()
