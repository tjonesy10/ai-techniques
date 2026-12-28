"""Fresh lab workload: Spider train databases disjoint from SParC dev databases."""
import argparse,hashlib,itertools,json,re,resource,sqlite3,tempfile,time,zipfile
from collections import Counter
from pathlib import Path
from runtime import schema_reports as g,tabular_views as v
from runtime.persistent_worker import canon,hash_of
from tools.x451_squall_reports import score,overlap,norm

SHA="00636695dabed6b5f4b8328a16b13e069a2f16591d5efcce57660669c85b121b"
IDENT=r"[A-Za-z_][A-Za-z_0-9]*"
LIT=r"""(?:[+-]?[0-9]+|'(?:[^']|'')*'|"(?:[^"]|"")*")"""
PAT=re.compile(rf"^\s*select\s+(count|sum)\s*\(\s*(\*|{IDENT})\s*\)\s+from\s+({IDENT})\s+where\s+({IDENT})\s*=\s*({LIT})\s*;?\s*$",re.I)
def ident(s):return '"'+s.replace('"','""')+'"'
def literal(x):return x[1:-1].replace(x[0]*2,x[0]) if x[0] in "'\"" else int(x)
def lexical(q,headers,p):
    f=p["filter"].split(":",1)[1]; m=p["measure"].split(":",1)[1] if p["measure"] else None
    cue=int(bool(re.search(r"\b(sum|total|combined|altogether)\b" if p["agg"]=="sum" else r"\b(how many|number of|count)\b",norm(q))))
    return score(q,str(p["value"])),cue,overlap(q,headers[f]),overlap(q,headers[m]) if m else 0
def project(rows):
    return [[None if c is None else str(c) for c in row] for row in rows]
def candidate_pool(s,rows):
    # Exact raw text literals, integer views; normalized text not SQL equality.
    active={col for i,(col,t) in enumerate(s["columns"]) if t=="int" and any(r[i] is not None for r in rows)}
    for i,(col,t) in enumerate(s["columns"]):
        if col.startswith("text:"):continue
        for value in sorted({r[i] for r in rows if r[i] is not None}):
            yield dict(filter=col,value=value,agg="count",measure=None)
            for measure in sorted(active):yield dict(filter=col,value=value,agg="sum",measure=measure)
def independent(s,rows,p):
    keys=[col for col,_ in s["columns"]]; fi=keys.index(p["filter"])
    hits=[r for r in rows if r[fi]==p["value"]]
    if not p["measure"]:return len(hits)
    mi=keys.index(p["measure"]); vals=[r[mi] for r in hits if r[mi] is not None]
    return sum(vals) if vals else None
def audit(r):
    if r["supported"]:
        assert r["gold"]==r["actual"] and r["target"]==r["value"]==r["revised"]
        assert r["none_held"] and r["tamper_held"] and r["stale_held"] and r["replayed"]
    else:assert r["actual"] is None
def once(archive):
    start=time.perf_counter();cpu=time.process_time();c=Counter();trace=[];used=set()
    with zipfile.ZipFile(archive) as z,tempfile.TemporaryDirectory() as tmp:
        train=json.loads(z.read("spider_data/train_spider.json"))
        dev={r["db_id"] for r in json.loads(z.read("spider_data/dev.json"))}
        for i,r in sorted(enumerate(train),key=lambda pair:hashlib.sha256(f"x454-v1:{pair[0]}".encode()).hexdigest()):
            m=PAT.fullmatch(r["query"])
            if not m:continue
            agg,measure,table,col,lit=m.groups();agg=agg.lower();dbid=r["db_id"]
            if agg=="sum" and measure=="*":continue
            c["grammar"]+=1
            key=(dbid,table.lower(),agg)
            if dbid in dev or key in used or c[agg+"_eligible"]>=100:c["excluded_split_or_cap"]+=1;continue
            if not re.fullmatch(IDENT,dbid):c["source_error"]+=1;continue
            path=Path(tmp)/(dbid+".sqlite")
            try:
                if not path.exists():path.write_bytes(z.read(f"spider_data/database/{dbid}/{dbid}.sqlite"))
                with sqlite3.connect(path.as_uri()+"?mode=ro",uri=True) as db:
                    db.execute("PRAGMA query_only=ON")
                    db.set_progress_handler(lambda: int(time.perf_counter()-query_start>2),1000)
                    query_start=time.perf_counter()
                    # Only the frozen read-only grammar is executed.
                    cols=[x[1] for x in db.execute("PRAGMA table_info("+ident(table)+")")]
                    lookup={x.lower():j for j,x in enumerate(cols)}
                    if col.lower() not in lookup or measure!="*" and measure.lower() not in lookup: c["source_error"]+=1;continue
                    val=literal(lit)
                    if isinstance(val,str) and lit.startswith('"') and val.lower() in lookup:c["ambiguous_quoted_identifier"]+=1;continue
                    target=db.execute(r["query"]).fetchone()[0]
                    rows=[list(x) for x in db.execute("SELECT * FROM "+ident(table)+" LIMIT 10001")]
            except (KeyError,sqlite3.Error,ValueError):c["source_error"]+=1;continue
            if type(target) is not int:c["noninteger_or_null_target"]+=1;continue
            used.add(key);c["eligible"]+=1;c[agg+"_eligible"]+=1
            rec=dict(id=i,db=dbid,table_hash=hash_of([dbid,table.lower()]),op=agg,target=target,supported=False,actual=None)
            headers={f"c{j}":h for j,h in enumerate(cols)}
            raw=project(rows)
            try:
                if any(isinstance(x,bytes) for row in rows for x in row):raise ValueError("blob")
                s,pr=v.expand(dbid+":"+table,[[k,h] for k,h in headers.items()],raw)
            except ValueError:c["shape_hold"]+=1;trace.append(rec);continue
            gold=dict(filter=v.view_id("c"+str(lookup[col.lower()]),"int" if type(val) is int else "raw"),value=val,agg=agg,measure=v.view_id("c"+str(lookup[measure.lower()]),"int") if agg=="sum" else None)
            rec["gold"]=hash_of(gold)
            # A COUNT(col) is interchangeable with COUNT(*) only on nonnull source.
            # Source disagreement is a failed coverage case, not an exclusion.
            if (agg=="count" and measure!="*" and any(row[lookup[measure.lower()]] is None for row in rows)) or not g.plan_ok(s,gold) or independent(s,pr,gold)!=target:
                c["semantic_hold"]+=1;trace.append(rec);continue
            q=r["question"]; pool=list(itertools.islice(candidate_pool(s,pr),100001))
            if len(pool)>100000:c["pool_bound_hold"]+=1;trace.append(rec);continue
            options=sorted(pool,key=lambda p:(lexical(q,headers,p),canon(p)),reverse=True)
            if gold not in options:c["catalog_hold"]+=1;trace.append(rec);continue
            pos=options.index(gold)+1;c["supported"]+=1;c[agg+"_supported"]+=1;c["top1"]+=pos==1;c["top5"]+=pos<=5;c[agg+"_top5"]+=pos<=5;c["corrections"]+=pos>5
            rec.update(rank=pos,pool=len(options))
            out=Path(tmp)/f"report-{i}.db";task=str(i)
            g.install(out,1,s,pr);o=g.open_offer(out,task,1,q,options[:5]);assert o["status"]=="opened"
            epoch=g.set_grant(out,task,True);body=dict(task=task,rev=1,offer=o["digest"],epoch=epoch,mode="none",plan=None)
            assert g.approve(out,body,g.sign(body))=={"status":"none"} and g.generate(out,task)=={"status":"held"}
            body.update(mode="select" if pos<=5 else "correct",plan=gold);sig=g.sign(body)
            assert g.approve(out,dict(body,epoch=epoch+1),sig)=={"status":"held"}
            assert g.approve(out,body,sig)=={"status":"accepted"}
            first=g.generate(out,task);assert first["status"]=="publish";report=first["report"]
            assert report["value"]==target and g.read(out,task,report)
            g.install(out,2,s,pr);assert not g.read(out,task,report)
            second=g.generate(out,task);assert second["status"]=="publish" and second["report"]["value"]==target
            assert g.approve(out,body,sig)=={"status":"replay"} and g.generate(out,task)==dict(status="reuse",report=second["report"])
            rec.update(supported=True,actual=hash_of(report["plan"]),value=report["value"],revised=second["report"]["value"],none_held=True,tamper_held=True,stale_held=True,replayed=True,receipt=report["receipt"],revised_receipt=second["report"]["receipt"])
            c["reports"]+=2;trace.append(rec)
    for r in trace:audit(r)
    corrupt=0
    sample=next((r for r in trace if r["supported"]),None)
    if sample:
        for k,value in (("actual","wrong"),("value",None),("stale_held",False)):
            try:audit(dict(sample,**{k:value}))
            except AssertionError:corrupt+=1
    return dict(counts=dict(c),trace=trace,corrupt=corrupt,wall_s=time.perf_counter()-start,cpu_s=time.process_time()-cpu,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
def main():
    p=argparse.ArgumentParser();p.add_argument("archive",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    assert hashlib.sha256(a.archive.read_bytes()).hexdigest()==SHA
    x=once(a.archive);y=once(a.archive);c=Counter(x["counts"]);n=c["eligible"];s=c["supported"];trace=x.pop("trace");other=y.pop("trace")
    x.update(gates=dict(cohort=n>=30 and c["count_eligible"]>=10 and c["sum_eligible"]>=10,coverage=n>0 and s>=.9*n,shortlist=n>0 and c["top5"]>=.8*n,reports=s>0 and c["reports"]==2*s,controls=x["corrupt"]==3,repeat=trace==other and x["counts"]==y["counts"]),trace_digest=hash_of(trace),repeat=y)
    a.out.mkdir(parents=True,exist_ok=True)
    for name,data in (("metrics",x),("receipts",trace)):(a.out/(name+".json")).write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
    print(json.dumps(x,sort_keys=True))
if __name__=="__main__":main()
