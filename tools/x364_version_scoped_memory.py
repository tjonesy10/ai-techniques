"""Version-scoped document pointers. Never execute source code or inspect solution/test fields."""
import argparse,collections,hashlib,json,math,re,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/"runs/X364-heldout-001"
ARMS=("global","library","latest","exact")
def sha(s):return hashlib.sha256(s).hexdigest()
def js(x):return json.dumps(x,indent=2,sort_keys=True)+"\n"
def read(source):
    manifest=json.loads((DEST/"source-manifest.json").read_text())
    for n,h in manifest["files"].items():assert sha((source/n).read_bytes())==h
    keys=("example_id","library","version","problem","name_of_class_or_func","docs")
    rows=[{k:r[k] for k in keys} for r in map(json.loads,(source/"dataset.jsonl").read_text().splitlines())]
    assert len(rows)==len({r["example_id"] for r in rows})==328
    assert all(isinstance(r["docs"],list) and r["docs"] and all(isinstance(u,str) for u in r["docs"]) for r in rows)
    return rows
def words(s):
    s=re.sub(r"([a-z0-9])([A-Z])",r"\1 \2",s)
    return re.findall(r"[a-z0-9]+",s.lower())
def version(v):
    m=re.fullmatch(r"\d+(?:\.\d+)*",v)
    return tuple(map(int,v.split("."))) if m else None
def build(rows,exclude=None):
    records={}
    for r in rows:
        if r["example_id"]==exclude:continue
        for url in set(r["docs"]):
            k=(r["library"],r["version"],url)
            a=records.setdefault(k,{"ids":set(),"names":set()});a["ids"].add(r["example_id"]);a["names"].add(r["name_of_class_or_func"])
    tokens={k:collections.Counter(words(" ".join(k+tuple(sorted(a["names"]))))) for k,a in records.items()}
    df=collections.Counter(w for x in tokens.values() for w in x)
    n=len(tokens);avg=sum(sum(x.values()) for x in tokens.values())/n
    versions=collections.defaultdict(set)
    for l,v,u in records:versions[l].add(v)
    latest={l:max(vs,key=lambda v:(version(v),v)) for l,vs in versions.items() if all(version(v) is not None for v in vs)}
    return records,tokens,df,avg,latest
def scope(k,q,arm,latest):
    l,v,_=k
    if arm=="global":return True
    if l!=q["library"]:return False
    if arm=="library":return True
    if arm=="latest":return v==latest.get(l)
    return v==q["version"]
def score_one(q,index,arm):
    records,tokens,df,avg,latest=index;start=time.process_time()
    terms=sorted(set(words(q["problem"]+" "+q["library"]+" "+q["version"])))
    n=len(tokens);rank=[]
    for k,c in tokens.items():
        if not scope(k,q,arm,latest):continue
        dl=sum(c.values());z=1.2*(.25+.75*dl/avg)
        s=math.fsum(math.log1p((n-df[w]+.5)/(df[w]+.5))*2.2*c[w]/(c[w]+z) for w in terms if c[w])
        rank.append((s,k))
    top=sorted(rank,key=lambda a:(-a[0],a[1]))[:3]
    return receipt(q,records,top,len(rank),time.process_time()-start)
def receipt(q,records,top,comparisons,cpu):
    gold=set(q.get("docs") or [])
    urls={k[2] for _,k in top}
    matches=gold&urls;wrong=sum(k[:2]!=(q["library"],q["version"]) for _,k in top)
    avail={k[2] for k in records if k[:2]==(q["library"],q["version"])}
    reciprocal=next((1/(i+1) for i,(_,k) in enumerate(top) if k[2] in gold),0.)
    return dict(top=[dict(key=list(k),score=s,source_ids=sorted(records[k]["ids"])) for s,k in top],
                comparisons=comparisons,cpu_s=cpu,scope_errors=wrong,distinct_urls=len(urls),recall=len(matches)/len(gold) if gold else None,
                hit=bool(matches) if gold else None,all=matches==gold if gold else None,mrr=reciprocal if gold else None,
                exact_scope_ceiling=len(avail&gold)/len(gold) if gold else None)
def independent(q,rows,excluded,arm):
    # Reconstruct tuples directly from independent source grouping, including source IDs.
    pointers=collections.defaultdict(list)
    for r in rows:
        if r["example_id"]==excluded:continue
        for u in sorted(set(r["docs"])):pointers[(r["library"],r["version"],u)].append(r)
    record={k:dict(ids={x["example_id"] for x in group}) for k,group in pointers.items()}
    docs={k:words(" ".join([*k,*sorted({x["name_of_class_or_func"] for x in group})])) for k,group in pointers.items()}
    lengths=[len(d) for d in docs.values()];n=len(lengths);avg=math.fsum(lengths)/n
    query=sorted(set(words(q["problem"]+" "+q["library"]+" "+q["version"])))
    idf={w:math.log1p((n-sum(w in d for d in docs.values())+.5)/(sum(w in d for d in docs.values())+.5)) for w in query}
    allowed=[k for k in docs if k[0]==q["library"]]
    if arm=="global":allowed=list(docs)
    if arm=="exact":allowed=[k for k in allowed if k[1]==q["version"]]
    if arm=="latest" and allowed:
        v={k[1] for k in allowed}
        newest=max(v,key=lambda s:(version(s),s)) if all(version(s) is not None for s in v) else None
        allowed=[k for k in allowed if k[1]==newest]
    rank=[]
    for k in allowed:
        d=docs[k];penalty=1.2*(.25+.75*len(d)/avg)
        val=math.fsum(idf[w]*2.2*d.count(w)/(d.count(w)+penalty) for w in query if w in d)
        rank.append((val,k))
    return receipt(q,record,sorted(rank,key=lambda a:(-a[0],a[1]))[:3],len(rank),0.)
def aggregate(rs):
    result={}
    for regime in ("full","leaveout","unknown"):
        by={}
        for arm in ARMS:
            z=[r for r in rs if r["regime"]==regime and r["arm"]==arm]
            good=[x for x in z if x["recall"] is not None];n=len(z)
            def mean(key):return math.fsum(x[key] for x in good)/len(good) if good else None
            by[arm]=dict(n=n,emitted=sum(bool(r["top"]) for r in z),scope_errors=sum(r["scope_errors"] for r in z),
                         queries_exposed=sum(r["scope_errors"]>0 for r in z),record_count=sum(len(r["top"]) for r in z),
                         recall=mean("recall"),hit=mean("hit"),all=mean("all"),mrr=mean("mrr"),ceiling=mean("exact_scope_ceiling"),
                         no_recoverable=sum(x["exact_scope_ceiling"]==0 for x in good),comparisons=sum(x["comparisons"] for x in z),
                         cpu_s=math.fsum(x["cpu_s"] for x in z))
            groups={}
            if good:
                for name in ("historical","latest"):
                    t=[x for x in good if x["age"]==name]
                    groups[name]=dict(n=len(t),recall=math.fsum(x["recall"] for x in t)/len(t) if t else None,scope_errors=sum(x["scope_errors"] for x in t))
                by[arm]["age"]=groups
                by[arm]["library"]={l:dict(n=len(t),recall=math.fsum(x["recall"] for x in t)/len(t),scope_errors=sum(x["scope_errors"] for x in t)) for l in sorted({x["library"] for x in good}) if (t:=[x for x in good if x["library"]==l])}
        result[regime]=by
    f=result["full"];l=result["leaveout"];u=result["unknown"];e=f["exact"]
    gates=dict(full_scope=e["scope_errors"]==0,full_coverage=e["emitted"]>=.95*e["n"],full_recall=e["recall"]>=f["library"]["recall"],
               full_comparisons=e["comparisons"]<=.5*f["global"]["comparisons"],leaveout_scope=l["exact"]["scope_errors"]==0,
               leaveout_recall=l["exact"]["recall"]>=l["library"]["recall"]-.05,unknown=u["exact"]["emitted"]==u["exact"]["scope_errors"]==0 and u["exact"]["n"]==25)
    return result,gates
def clean(x):return {k:v for k,v in x.items() if k!="cpu_s"}
def run(source,out,audit=False):
    rows=read(source);allrs=[];start=time.process_time();buildtime=0
    t=time.process_time();full=build(rows);buildtime+=time.process_time()-t
    def process(q,regime,index,exclude=None):
        for arm in ARMS:
            val=score_one(q,index,arm)
            if audit:
                alt=independent(q,rows,exclude,arm)
                assert clean(val)==clean(alt),(regime,q["example_id"],arm)
            allrs.append(dict(id=q["example_id"],library=q["library"],version=q["version"],regime=regime,arm=arm,
                              age="latest" if q["version"]==full[-1].get(q["library"]) else "historical",**val))
    for q in rows:process(q,"full",full)
    for q in rows:
        t=time.process_time();idx=build(rows,q["example_id"]);buildtime+=time.process_time()-t
        process(q,"leaveout",idx,q["example_id"])
    for l in sorted({r["library"] for r in rows}):
        q=dict(next(r for r in rows if r["library"]==l));q.update(example_id="unknown:"+l,version="0.0.0-x364-unsupported",docs=[])
        assert (l,q["version"]) not in {(r["library"],r["version"]) for r in rows}
        process(q,"unknown",full)
    assert len(allrs)==(328*2+25)*4
    result,gates=aggregate(allrs);report=dict(groups=result,gates=gates,build_cpu_s=buildtime,score_and_build_cpu_s=time.process_time()-start,scope_records=len(full[0]))
    if audit:
        old=json.loads((out/"rows.json").read_text());assert list(map(clean,allrs))==list(map(clean,old))
        oldreport=json.loads((out/"report.json").read_text());oldgroups,oldgates=aggregate(old);assert oldgroups==oldreport["groups"] and gates==oldgates==oldreport["gates"]
        (out/"audit.json").write_text(js(dict(rows=len(allrs),independent_rank_reconstruction=True,queries=328*2+25,source_rows=len(rows))))
    else:
        for name,value in (("rows",allrs),("report",report)):(out/(name+".json")).write_text(js(value))
    return report
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);r=run(a.source,a.output,a.audit);print(json.dumps({k:v for k,v in r.items() if k!="groups"}))
if __name__=="__main__":main()
