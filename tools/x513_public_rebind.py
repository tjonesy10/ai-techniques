"""Source-vintage receipts bind current evidence separately from numeric reuse."""
import argparse
import copy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import resource
import sqlite3
import statistics
import tempfile
import time
from lxml import html
from tools.x445_g17_vintages import FirstTable, DEV, DEV_EXPECT, MONTH_NAMES

OLD, GAP, NEW = "2026-11-17", "2026-11-24", "2026-12-16"
SOURCES = {
    OLD: ("nov.html", "ef169383a93e78a48c1151e410f6291a816e0426740e478f70d31cf9b39e8c82"),
    GAP: ("revision.html", "2031a13d2089b36c4a48844717c293337cc9b050c2257572298f548f756a2dab"),
    NEW: ("dec.html", "30bc2369d4abbae65c5e70608411748b2199f8fc0ff2d79858a8a3e1e2669510"),
}
ROWS = (("final",8,"Final Products"), ("nonindustrial",11,"Nonindustrial supplies"), ("construction",12,"Construction"))
MODES = ("current", "historical_old", "historical_new", "unspecified")
QUERIES = [(s, unit, start, size, op) for s, _, _ in ROWS
           for unit in ("index","mom_percent") for size in (1,2,3,5)
           for start in range(6, 12-size) for op in ("sum","median_low")]
def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"))
def raw(source, date):
    file, sha = SOURCES[date]
    data = (source/file).read_bytes()
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError("source hash mismatch: "+date)
    return data

def parse(source, date, independent=False):
    data = raw(source,date)
    if independent:
        parser = FirstTable()
        parser.feed(data.decode("utf-8"))
        rows = parser.rows
        base = 2017 if date==OLD else 2022
        start = 5 if date==OLD else 6
        assert rows[0][1] == f"{base}=100"
        assert rows[2][:6] == [MONTH_NAMES[m-5]+("[p]" if m==start+5 else "[r]") for m in range(start,start+6)]
    else:
        table = html.fromstring(data).xpath("//table")[0]
        rows = [[" ".join(c.text_content().split()) for c in r.xpath("./th|./td")] for r in table.xpath(".//tr")]
        base = int(rows[0][1].split("=")[0])
        start = MONTH_NAMES.index(rows[2][0].split("[")[0])+5
        labels = {r[0]:r for r in rows if len(r)==14}
    out = {}
    for series, i, label in ROWS+DEV:
        row = rows[i] if independent else labels[label]
        assert row[0]==label and len(row)==14
        for month in range(6,11):
            offset = month-start
            status = ("p" if offset==5 else "r") if independent else rows[2][offset].split("[")[1][0]
            for unit,col in (("index",1+offset),("mom_percent",7+offset)):
                if independent:
                    a,b = row[col].lstrip("-").split(".")
                    assert len(b)==1
                    value = (int(a or "0")*10+int(b))*(-1 if row[col].startswith("-") else 1)
                else:
                    v=Decimal(row[col])*10
                    assert v==int(v)
                    value=int(v)
                out[(series,unit,month)] = dict(series=series,unit=unit,month=month,value=value,base=base,status=status,release=date,sha256=SOURCES[date][1],row=label,column=col)
    return out

def sources(source, independent=False):
    rev = " ".join(html.fromstring(raw(source,GAP)).text_content().split())
    assert "November 24, 2026" in rev and "base year to 2022" in rev
    out={d:parse(source,d,independent) for d in (OLD,NEW)}
    for series, expected in DEV_EXPECT.items():
        for d, values in zip((OLD,NEW),expected):
            assert [out[d][series,"mom_percent",m]["value"] for m in range(6,11)]==list(values)
    return out

def receipt(query,mode,dependencies,value):
    return {"query":list(query),"mode":mode,"status":"answer","dependencies":dependencies,"result":value}

def key(query,deps):
    # Index levels cannot cross base-year boundaries. Percentage changes
    # are explicitly descriptive operations on the printed percentages.
    return canonical(["v1", query, [d["value"] for d in deps], deps[0]["base"] if query[1]=="index" else None])

def value(query,deps):
    v=[d["value"] for d in deps]
    return sum(v) if query[-1]=="sum" else sorted(v)[(len(v)-1)//2]

def oracle(refs,stage,query,mode):
    if mode=="unspecified":
        return {"query":list(query),"mode":mode,"status":"ask"}
    date = { "current":(OLD,None,NEW)[stage], "historical_old":OLD, "historical_new":NEW if stage==2 else None}[mode]
    if date is None:
        return {"query":list(query),"mode":mode,"status":"wait"}
    series,unit,start,size,op=query
    deps=[refs[date][series,unit,m] for m in range(start,start+size)]
    values=[d["value"] for d in deps]
    result=statistics.median_low(values) if op=="median_low" else sum(values)
    return dict(query=list(query),mode=mode,status="answer",dependencies=deps,result=result)

def arm(source,persistent):
    cpu,wall=time.process_time(),time.perf_counter()
    parsed=sources(source)
    misses=hits=prior_current=prior_index=0
    outputs=[]
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/"worker.db"
        c=sqlite3.connect(path,isolation_level=None)
        c.executescript("""
        PRAGMA synchronous=FULL;
        CREATE TABLE event(stage INTEGER PRIMARY KEY, date TEXT NOT NULL, ingested INTEGER NOT NULL);
        CREATE TABLE cell(date TEXT, series TEXT, unit TEXT, month INTEGER, body TEXT NOT NULL, PRIMARY KEY(date,series,unit,month));
        CREATE TABLE calculation(key TEXT PRIMARY KEY,result INTEGER NOT NULL, first_stage INTEGER NOT NULL);
        CREATE TABLE receipt(stage INTEGER,position INTEGER, body TEXT NOT NULL, PRIMARY KEY(stage,position));
        """)
        for stage,date in enumerate((OLD,GAP,NEW)):
            c.execute("BEGIN IMMEDIATE")
            c.execute("INSERT INTO event VALUES(?,?,?)",(stage,date,int(date!=GAP)))
            if date!=GAP:
                c.executemany("INSERT INTO cell VALUES(?,?,?,?,?)",((date,*k,canonical(v)) for k,v in parsed[date].items()))
            events=c.execute("SELECT date,ingested FROM event ORDER BY stage").fetchall()
            available={d for d,ok in events if ok}
            current=events[-1][0] if events[-1][1] else None
            stage_cache={}
            stage_out=[]
            for query in QUERIES:
                series,unit,start,size,op=query
                for mode in MODES:
                    target={"current":current,"historical_old":OLD,"historical_new":NEW,"unspecified":None}[mode]
                    if mode=="unspecified" or target not in available:
                        out=dict(query=list(query),mode=mode,status="ask" if mode=="unspecified" else "wait")
                    else:
                        deps=[json.loads(c.execute("SELECT body FROM cell WHERE date=? AND series=? AND unit=? AND month=?",(target,series,unit,m)).fetchone()[0]) for m in range(start,start+size)]
                        k=key(query,deps)
                        if persistent:
                            cached=c.execute("SELECT result,first_stage FROM calculation WHERE key=?",(k,)).fetchone()
                        else:
                            cached=stage_cache.get(k)
                        if cached is None:
                            result=value(query,deps)
                            misses+=1
                            if persistent:
                                c.execute("INSERT INTO calculation VALUES(?,?,?)",(k,result,stage))
                            else:
                                stage_cache[k]=(result,stage)
                        else:
                            result,first=cached
                            hits+=1
                            if stage==2 and mode=="current" and first==0:
                                prior_current+=1
                                prior_index+=int(unit=="index")
                        out=receipt(query,mode,deps,result)
                    c.execute("INSERT INTO receipt VALUES(?,?,?)",(stage,len(stage_out),canonical(out)))
                    stage_out.append(out)
            c.execute("COMMIT")
            outputs.append(stage_out)
        stored=[json.loads(x[0]) for x in c.execute("SELECT body FROM receipt ORDER BY stage,position")]
        assert stored==[x for group in outputs for x in group]
        n,bytes_=c.execute("SELECT count(*),coalesce(sum(length(key)+8+8),0) FROM calculation").fetchone()
        c.close()
        db_size=path.stat().st_size
    return outputs,dict(cpu=time.process_time()-cpu,wall=time.perf_counter()-wall,misses=misses,hits=hits,safe_cross_revision_current=prior_current,cross_base_index_hits=prior_index,cache_entries=n,cache_logical_bytes=bytes_,db_bytes=db_size)

def audit(refs, outputs):
    expected=[[oracle(refs,stage,q,m) for q in QUERIES for m in MODES] for stage in range(3)]
    exact=sum(a==b for aa,bb in zip(outputs,expected) for a,b in zip(aa,bb))
    assert len(QUERIES)==156
    stale=hist=mutants=0
    # Independent current authority check against a fresh stage oracle,
    # not a digest check against the prior receipt.
    for i,q in enumerate(QUERIES):
        j=i*len(MODES)
        old=outputs[0][j]
        for stage in (1,2):
            stale+=int(old!=oracle(refs,stage,q,"current"))
        hist+=int(outputs[0][j+1]==outputs[2][j+1]==oracle(refs,2,q,"historical_old"))
        fresh=outputs[2][j]
        expected_fresh=oracle(refs,2,q,"current")
        for field in ("release","sha256","base","value","status","row","column","month","unit","operation","result"):
            bad=copy.deepcopy(fresh)
            if field=="operation":
                bad["query"][-1]="median_low" if q[-1]=="sum" else "sum"
            elif field=="result":
                bad["result"]+=1
            else:
                d=bad["dependencies"][0]
                d[field]=d[field]+1 if isinstance(d[field],int) else d[field]+"-wrong"
            mutants+=int(bad!=expected_fresh)
    return dict(exact=exact,total=1872,stale_rejected=stale,historical_preserved=hist,mutants_rejected=mutants)

def run(source):
    t=time.process_time()
    refs=sources(source,True)
    assert refs==sources(source)
    parse_audit=time.process_time()-t
    outcomes=[]
    common=None
    for repeat in range(2):
        row={}
        for name in ("direct","persistent"):
            out,metrics=arm(source,name=="persistent")
            t=time.process_time()
            metrics.update(audit(refs,out))
            metrics["audit_cpu"]=time.process_time()-t
            h=hashlib.sha256(canonical(out).encode()).hexdigest()
            if common is None:common=h
            metrics["digest"]=h
            row[name]=metrics
        outcomes.append(row)
    all_arms=[a for row in outcomes for a in row.values()]
    gates=[True,
           all(a["exact"]==1872 for a in all_arms),
           all(a["stale_rejected"]==312 and a["historical_preserved"]==156 for a in all_arms),
           all(a["mutants_rejected"]==1716 and a["digest"]==common for a in all_arms),
           all(row["persistent"]["safe_cross_revision_current"]>0 and row["persistent"]["cross_base_index_hits"]==0 for row in outcomes),
           all(row["persistent"]["cpu"]<=.8*row["direct"]["cpu"] for row in outcomes)]
    return dict(runs=outcomes,gates=gates,parse_audit_cpu=parse_audit,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,source_pins=SOURCES)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    result=run(args.source)
    args.output.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
