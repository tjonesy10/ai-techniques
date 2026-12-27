"""External-memory retrieval of publisher coordinates; never use reference fields to rank."""
import ast, hashlib, json, math, re, resource, sys, time
from collections import Counter, defaultdict
from pathlib import Path
import pyarrow.parquet as pq

ARMS=("recency","flat","window","fusion")
LIMIT=16384; MAX_TURNS=8
def tokens(s): return re.findall(r"[a-z0-9]+",s.lower())
class Index:
    def __init__(self,docs):
        self.n=len(docs); self.lengths=[len(d) for d in docs]
        self.avg=sum(self.lengths)/max(self.n,1) or 1
        self.post=defaultdict(list)
        for i,d in enumerate(docs):
            for word,value in Counter(d).items(): self.post[word].append((i,value))
    def scores(self,query):
        out=[0.0]*self.n
        for word in sorted(set(query)):
            hits=self.post.get(word,[])
            idf=math.log(1+(self.n-len(hits)+.5)/(len(hits)+.5))
            for i,tf in hits:
                norm=1.2*(.25+.75*self.lengths[i]/self.avg)
                out[i]+=idf*tf*2.2/(tf+norm)
        return out
def rank(scores):return sorted(range(len(scores)),key=lambda i:(-scores[i],i))
def pack(order,turns,duplicates):
    picked=[]; size=0
    for i in order:
        turn=turns[i]; n=len(turn["content"].encode("utf-8"))
        if turn["id"] in duplicates:continue
        if size+n<=LIMIT:
            picked.append(turn["id"]); size+=n
        if len(picked)>=MAX_TURNS:break
    return picked,size
def ids(value):
    if type(value) is int:return {value}
    if isinstance(value,(list,dict)):
        children=value if isinstance(value,list) else value.values()
        out=set()
        for child in children: out.update(ids(child))
        return out
    raise ValueError("noninteger coordinate")
def reference(probe,universe,duplicates):
    if "source_chat_ids" not in probe:return None,"missing"
    try: g=ids(probe["source_chat_ids"])
    except ValueError:return None,"malformed"
    if not g:return None,"empty"
    if g & duplicates or not g<=universe:return None,"unresolved"
    return g,"valid"
def main():
    manifest=json.loads(Path(sys.argv[1]).read_text()); path=Path(sys.argv[2])
    assert path.stat().st_size==manifest["bytes"] and hashlib.sha256(path.read_bytes()).hexdigest()==manifest["sha256"]
    start=time.time(); cpu=defaultdict(float); rows=[]; source=[]
    parquet=pq.ParquetFile(path);assert parquet.metadata.num_rows==manifest["expected_rows"]
    for n,row in enumerate(parquet.iter_batches(batch_size=1,columns=["conversation_id","chat","probing_questions"])):
        if n in manifest["excluded_row_indices"]:continue
        r=row.to_pylist()[0]; turns=[t for group in r["chat"] for t in group]
        mult=Counter(t["id"] for t in turns); duplicates={i for i,k in mult.items() if k!=1}
        universe=set(mult); content_bytes=sum(len(t["content"].encode()) for t in turns)
        source.append(dict(row=n,conversation_id=r["conversation_id"],turns=len(turns),source_bytes=content_bytes,duplicate_ids=len(duplicates)))
        probes=ast.literal_eval(r["probing_questions"])
        qs=[(cat,j,p) for cat,ps in probes.items() for j,p in enumerate(ps)]
        # Isolated fit for each independently timed arm, same task inputs.
        for arm in ARMS:
            t0=time.process_time()
            if arm!="recency":
                docs=[tokens(t["content"]) for t in turns]
                if arm in ("fusion","flat"): full=Index(docs)
                if arm in ("fusion","window"):
                    windows=[]; owner=[]
                    for i,doc in enumerate(docs):
                        for at in range(0,max(len(doc),1),32):
                            windows.append(doc[at:at+64]);owner.append(i)
                    win=Index(windows)
            for cat,j,p in qs:
                query=tokens(p["question"])
                if arm=="recency": order=list(reversed(range(len(turns))))
                if arm in ("flat","fusion"): fr=rank(full.scores(query))
                if arm in ("window","fusion"):
                    mx=[0.0]*len(turns)
                    for i,s in zip(owner,win.scores(query)):mx[i]=max(mx[i],s)
                    wr=rank(mx)
                if arm=="flat": order=fr
                if arm=="window": order=wr
                if arm=="fusion":
                    score=[0.0]*len(turns)
                    for ranks in (fr,wr):
                        for k,i in enumerate(ranks,1):score[i]+=1/(20+k)
                    order=rank(score)
                picked,size=pack(order,turns,duplicates)
                gold,status=reference(p,universe,duplicates)
                rows.append(dict(row=n,category=cat,probe=j,arm=arm,selected=picked,bytes=size,
                                 ref_status=status,ref_count=len(gold or ()),hits=len(set(picked)&(gold or set()))))
            cpu[arm]+=time.process_time()-t0
    Path(sys.argv[3]).write_text(json.dumps(dict(source=source,rows=rows,cpu_seconds=dict(cpu),wall_seconds=time.time()-start,
                                                 max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),separators=(",",":"))+"\n")
if __name__=="__main__": main()
