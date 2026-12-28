"""Fresh table-disjoint SQUALL typed numeric COUNT/SUM transfer."""
import argparse,csv,hashlib,io,json,re,resource,tempfile,time,zipfile
from collections import Counter
from pathlib import Path
from runtime import schema_reports as g
from tools.x451_squall_reports import norm,score,overlap,verify_inputs,WTQ_ROOT
from runtime.persistent_worker import hash_of,canon

COL=r"c[1-9][0-9]*"
NUM=r"[+-]?[0-9]+"
PAT=re.compile(rf"select (count|sum) \( (\*|{COL}(?:_number)?) \) from w where ({COL})(_number)? = ({NUM}|'(?:[^']|'')*')")
def integer(x):
    return int(x) if re.fullmatch(NUM,x) and abs(int(x))<=10**9 else None
def colidx(c):
    return int(c.split("_")[0][1:])-1
def schema(table,rows):
    kinds=[]
    for column in zip(*rows):
        kinds.append("int" if any(column) and all(not x or integer(x) is not None for x in column) else "text")
    return dict(table=table,columns=[[f"c{i+1}",k] for i,k in enumerate(kinds)]), None
def project(s,rows):
    return [[None if not x else integer(x) if t=="int" else x for x,(_,t) in zip(r,s["columns"])] for r in rows]
def rank(question,headers,plan):
    q=norm(question)
    agg=plan["agg"]
    cue=int(bool(re.search(r"\b(total|combined|sum|altogether)\b" if agg=="sum" else r"\b(how many|number of|count)\b",q)))
    fm=overlap(q,headers[colidx(plan["filter"])])
    mm=overlap(q,headers[colidx(plan["measure"])]) if plan["measure"] else 0
    return (score(q,str(plan["value"])),cue,fm+mm,mm,fm)
def raw_expected(rows,fi,lit,numeric,agg,mi):
    selected=[r for r in rows if (integer(r[fi]) if numeric else r[fi])==lit]
    if agg=="count":return len(selected)
    vals=[integer(r[mi]) for r in selected if r[mi]]
    if any(x is None for x in vals):return None
    return sum(vals) if vals else None
def audit(r):
    if r["supported"]:
        assert r["gold"]==r["actual"] and r["target"]==r["value"]==r["revised"]
        assert r["none_held"] and r["tamper_held"] and r["stale_held"] and r["replayed"]
    else:assert r["actual"] is None
def once(a,b,previous):
    start=time.perf_counter();cpu=time.process_time();counts=Counter();trace=[]; used=set(previous)
    with zipfile.ZipFile(b) as z,tempfile.TemporaryDirectory() as tmp:
        for r in sorted(json.loads(a.read_text()),key=lambda r:hashlib.sha256(r["nt"].encode()).hexdigest()):
            if counts["eligible"]>=200:break
            m=PAT.fullmatch(" ".join(x[1] for x in r["sql"]))
            if not m:continue
            agg,measure,col,suffix,literal=m.groups()
            if agg=="count" and (not suffix or measure.endswith("_number")) or agg=="sum" and not measure.endswith("_number"):continue
            counts["grammar"]+=1
            if r["tbl"] in used:counts["table_excluded"]+=1;continue
            p1,p2=r["tbl"].split("_")
            try:
                raw=z.read(f"{WTQ_ROOT}/csv/{p1}-csv/{p2}.csv")
                table=list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
            except (KeyError,UnicodeError):counts["source_missing"]+=1;continue
            if len(table)<2:counts["shape"]+=1;continue
            h,rows=table[0],[[norm(v) for v in row] for row in table[1:]]
            fi=colidx(col);mi=None if measure=="*" else colidx(measure)
            if fi>=len(h) or mi is not None and mi>=len(h) or any(len(row)!=len(h) for row in rows):counts["shape"]+=1;continue
            if agg=="count" and mi is not None and any(not row[mi] for row in rows):counts["nullable_count"]+=1;continue
            if bool(suffix)!=not_quote(literal):counts["literal_type"]+=1;continue
            lit=integer(literal) if suffix else norm(literal[1:-1].replace("''","'"))
            target=integer(str(r["tgt"]))
            if lit is None or lit=="" or target is None:counts["unsupported_literal_or_target"]+=1;continue
            if target!=raw_expected(rows,fi,lit,bool(suffix),agg,mi):counts["source_disagreement"]+=1;continue
            used.add(r["tbl"]);counts["eligible"]+=1;counts[agg+"_eligible"]+=1
            s,_=schema(r["tbl"],rows);projected=project(s,rows)
            gold=dict(filter=col,value=lit,agg=agg,measure=measure.split("_")[0] if agg=="sum" else None)
            rec=dict(id=r["nt"],table=r["tbl"],table_sha=hashlib.sha256(raw).hexdigest(),gold=hash_of(gold),target=target,supported=False,actual=None)
            if not g.schema_ok(s) or not g.rows_ok(s,projected) or not g.plan_ok(s,gold):counts["schema_hold"]+=1;trace.append(rec);continue
            q=" ".join(r["nl"])
            # Only question, headers, projected source are passed to proposal ranking.
            options=sorted(g.catalog(s,projected),key=lambda p:(rank(q,h,p),canon(p)),reverse=True)
            if gold not in options:counts["catalog_hold"]+=1;trace.append(rec);continue
            counts["supported"]+=1;counts[agg+"_supported"]+=1
            pos=options.index(gold)+1
            counts["top1"]+=int(pos==1);counts["top5"]+=int(pos<=5);counts["corrections"]+=int(pos>5)
            counts[agg+"_top5"]+=int(pos<=5)
            rec.update(rank=pos,pool=len(options))
            db=Path(tmp)/(r["nt"]+".db")
            g.install(db,1,s,projected)
            o=g.open_offer(db,r["nt"],1,q,options[:5]);assert o["status"]=="opened"
            epoch=g.set_grant(db,r["nt"],True)
            body=dict(task=r["nt"],rev=1,offer=o["digest"],epoch=epoch,mode="none",plan=None)
            assert g.approve(db,body,g.sign(body))=={"status":"none"} and g.generate(db,r["nt"])=={"status":"held"}
            body.update(mode="select" if pos<=5 else "correct",plan=gold)
            sig=g.sign(body);assert g.approve(db,dict(body,epoch=epoch+1),sig)=={"status":"held"}
            assert g.approve(db,body,sig)=={"status":"accepted"}
            first=g.generate(db,r["nt"]);assert first["status"]=="publish"
            report=first["report"];assert report["value"]==target and g.read(db,r["nt"],report)
            g.install(db,2,s,projected)
            assert not g.read(db,r["nt"],report)
            second=g.generate(db,r["nt"]);assert second["status"]=="publish" and second["report"]["value"]==target
            assert g.approve(db,body,sig)=={"status":"replay"} and g.generate(db,r["nt"])==dict(status="reuse",report=second["report"])
            rec.update(supported=True,actual=hash_of(report["plan"]),value=report["value"],revised=second["report"]["value"],none_held=True,tamper_held=True,stale_held=True,replayed=True,receipt=report["receipt"],revised_receipt=second["report"]["receipt"])
            counts["reports"]+=2;trace.append(rec)
            if counts["eligible"]>=200:break
    for rec in trace:audit(rec)
    corrupt=0
    sample=next((r for r in trace if r["supported"]),None)
    if sample:
        for k,v in (("actual","wrong"),("value",None),("stale_held",False)):
            try:audit(dict(sample,**{k:v}))
            except AssertionError:corrupt+=1
    return dict(counts=dict(counts),trace=trace,corrupt=corrupt,wall_s=time.perf_counter()-start,cpu_s=time.process_time()-cpu,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
def not_quote(x):return not x.startswith("'")
def main():
    p=argparse.ArgumentParser();p.add_argument("squall",type=Path);p.add_argument("wtq",type=Path);p.add_argument("out",type=Path);args=p.parse_args()
    verify_inputs(args.squall,args.wtq)
    previous={x["table"] for x in json.loads(Path("runs/X451-heldout-001/receipts.json").read_text())}
    a=once(args.squall,args.wtq,previous);b=once(args.squall,args.wtq,previous);c=Counter(a["counts"]);n=c["eligible"];s=c["supported"]
    trace=a.pop("trace");other=b.pop("trace")
    a.update(gates=dict(cohort=n>=30 and c["count_eligible"]>=10 and c["sum_eligible"]>=10,coverage=n>0 and s>=.9*n,shortlist=n>0 and c["top5"]>=.8*n,reports=s>0 and c["reports"]==2*s,controls=a["corrupt"]==3,repeat=trace==other and a["counts"]==b["counts"]),trace_digest=hash_of(trace),repeat=b)
    args.out.mkdir(parents=True,exist_ok=True)
    for name,data in (("metrics",a),("receipts",trace)):(args.out/(name+".json")).write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
    print(json.dumps(a,sort_keys=True))
if __name__=="__main__":main()
