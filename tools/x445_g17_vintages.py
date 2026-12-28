"""Public Fed vintage transfer using actual X435 Rust/SQLite receipt settlement.
Only local synthetic authorization and published source information.
"""
import argparse
from collections import Counter
from decimal import Decimal
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import resource
import tempfile
import time
from lxml import html
from runtime.verified.adapters import authenticated_receipt_fixture as auth
from runtime.verified.adapters.proposal_acceptance_fixture import no_duplicates

FILES={"2026-11-17":("nov.html","3eff1fed061a1c4c728c4cb0e5d555cbdbea0d8753829fbd0dcf609e95b9d364"),
       "2026-12-16":("dec.html","d7ab9dd22c55a35eca990cee13c267dae31cd8d024bfa30ff9c5daeea9c4bc71"),
       "2026-11-24":("revision.html","317807af7a252ca76e095307aa1d481cebb61bf1993acafe4ce4aeaa8a8c7842")}
OLD,NEW,GAP="2026-11-17","2026-12-16","2026-11-24"
DEV=(("total",4,"Total index"),("manufacturing",16,"Manufacturing (see note below)"))
HELD=(("consumer",9,"Consumer goods"),("equipment",10,"Business equipment"),("materials",13,"Materials"),("mining",18,"Mining"),("utilities",19,"Utilities"))
MONTH_NAMES=("May","June","July","Aug.","Sept.","Oct.","Nov.")
KEYS=[(s,month,unit) for s,_,_ in HELD for month in ("2026-07","2026-08","2026-09","2026-10") for unit in ("index","mom_percent")]
DEV_EXPECT={"total":((3,2,-1,7,-4),(2,3,0,6,-4)),"manufacturing":((3,1,-2,3,3),(2,1,-2,3,4))}
MODES=("current","historical_old","historical_new","unspecified")
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()

def candidates(source,date):
    file,sha=FILES[date]
    raw=(source/file).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==sha
    tab=html.fromstring(raw).xpath("//table")[0]
    rows=tab.xpath(".//tr")
    cell=lambda x:" ".join(x.text_content().split())
    base=int(cell(rows[0].xpath("./th|./td")[1]).split("=")[0])
    months=[]
    for h in rows[2].xpath("./th")[:6]:
        name=cell(h);short,status=name.split("[")
        months.append((f"2026-{MONTH_NAMES.index(short)+5:02d}",status[0]))
    assert len(months)==6
    by_label={cell(r.xpath("./th|./td")[0]):r for r in rows if r.xpath("./th|./td") and len(r.xpath("./th|./td"))==14}
    out={}
    for series,_,name in DEV+HELD:
        row=by_label[name]
        cs=row.xpath("./th|./td")
        for j,(month,status) in enumerate(months):
            for offset,unit in ((1,"index"),(7,"mom_percent")):
                value=Decimal(cell(cs[j+offset]))*10
                assert value==int(value)
                key=(series,month,unit)
                out[key]=dict(series=series,month=month,unit=unit,base=base,value_tenths=int(value),status=status,
                              release=date,sha256=sha,row=name,column=j+offset,table=0)
    return out

class FirstTable(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_table=False;self.finished=False;self.row=None;self.cell=None;self.rows=[]
    def handle_starttag(self,tag,attrs):
        if self.finished:return
        if tag=="table":self.in_table=True
        if not self.in_table:return
        if tag=="tr":self.row=[]
        if tag in ("td","th"):self.cell=[]
    def handle_data(self,data):
        if self.cell is not None:self.cell.append(data)
    def handle_endtag(self,tag):
        if not self.in_table or self.finished:return
        if tag in ("td","th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()));self.cell=None
        if tag=="tr" and self.row is not None:
            self.rows.append(self.row);self.row=None
        if tag=="table":self.finished=True;self.in_table=False

def independent(source,date):
    file,sha=FILES[date];raw=(source/file).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==sha
    p=FirstTable();p.feed(raw.decode("utf-8"));rows=p.rows
    expected_base=2017 if date==OLD else 2022
    assert rows[0][1]==str(expected_base)+"=100"
    names=MONTH_NAMES[:6] if date==OLD else MONTH_NAMES[1:]
    start=5 if date==OLD else 6
    assert rows[2][:6]==[n+("[p]" if j==5 else "[r]") for j,n in enumerate(names)]
    out={}
    for series,index,name in DEV+HELD:
        assert rows[index][0]==name and len(rows[index])==14
        for month in range(start,start+6):
            for unit,col in (("index",month-start+1),("mom_percent",month-start+7)):
                # No reuse of candidate's Decimal/header parser.
                sign=-1 if rows[index][col].startswith("-") else 1
                a,b=rows[index][col].lstrip("-").split(".")
                value=sign*(int(a or "0")*10+int(b))
                key=(series,f"2026-{month:02d}",unit)
                out[key]={"series":series,"month":key[1],"unit":unit,"base":expected_base,"value_tenths":value,
                    "status":"p" if month==start+5 else "r","release":date,"sha256":sha,"row":name,"column":col,"table":0}
    return out

def verify_sources(source):
    raw=(source/FILES[GAP][0]).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==FILES[GAP][1]
    rev=" ".join(html.fromstring(raw).text_content().split())
    assert "November 24, 2026" in rev and "base year to 2022" in rev
    parsed={d:candidates(source,d) for d in (OLD,NEW)}
    refs={d:independent(source,d) for d in (OLD,NEW)}
    assert parsed==refs
    for s,pairs in DEV_EXPECT.items():
        for date,values in zip((OLD,NEW),pairs):
            assert [refs[date][s,f"2026-{i:02d}","mom_percent"]["value_tenths"] for i in range(6,11)]==list(values)
    return parsed,refs

def setup(provider,local):
    with auth.connect(provider) as p:
        p.executescript(auth.PROVIDER+"""
CREATE TABLE events(seq INTEGER PRIMARY KEY, release TEXT NOT NULL UNIQUE, ingested INTEGER NOT NULL);
CREATE TABLE cells(release TEXT,series TEXT,month TEXT,unit TEXT, body TEXT NOT NULL, PRIMARY KEY(release,series,month,unit));
CREATE TABLE claims(effect INTEGER PRIMARY KEY, body TEXT NOT NULL);
""")
        for name in ("events","cells","claims","observed"):auth.immutable(p,name)
        p.execute("INSERT INTO policy VALUES(1,1,1)")
    with auth.connect(local) as l:
        l.executescript(auth.LOCAL)
        auth.immutable(l,"dispatch");auth.immutable(l,"settled")

def advance(p,date,rows):
    with auth.connect(p) as c:
        c.execute("BEGIN IMMEDIATE")
        c.execute("INSERT INTO events VALUES((SELECT COUNT(*)+1 FROM events),?,?)",(date,int(rows is not None)))
        if rows is not None:
            c.executemany("INSERT INTO cells VALUES(?,?,?,?,?)",((date,*k,canonical(v)) for k,v in rows.items()))
        c.execute("COMMIT")

def propose(p,key,mode,arm):
    with auth.connect(p) as c:
        events=c.execute("SELECT release,ingested FROM events ORDER BY seq").fetchall()
        if mode=="unspecified":return {"status":"ask"}
        latest=next((d for d,b in reversed(events) if b),None)
        if arm=="latest":target=latest
        elif mode=="current":target=events[-1][0] if arm=="revision" else latest
        else:target=OLD if mode=="historical_old" else NEW
        if target is None:return {"status":"wait"}
        cell=c.execute("SELECT body FROM cells WHERE release=? AND series=? AND month=? AND unit=?",(target,*key)).fetchone()
        if cell is None:return {"status":"wait"}
        return {"status":"answer","cell":json.loads(cell[0])}

def expected(refs,stage,key,mode):
    if mode=="unspecified":return {"status":"ask"}
    if mode=="current":
        d=(OLD,None,NEW)[stage]
    elif mode=="historical_old":d=OLD
    else:d=NEW if stage==2 else None
    return {"status":"answer","cell":refs[d][key]} if d else {"status":"wait"}

def issue(p,l,k,req,proposal):
    body=canonical([req,proposal]);fields=(1,1,k,auth.digest(body.encode()),k)
    env=(*fields,auth.sign(fields))
    with auth.connect(p) as c:
        c.execute("BEGIN IMMEDIATE")
        c.execute("INSERT INTO claims VALUES(?,?)",(k,body))
        c.execute("INSERT INTO observed VALUES(?,?,?,?,?,?)",env)
        c.execute("INSERT INTO grants VALUES(1,1,?,1,1,1)",(k,))
        c.execute("COMMIT")
    with auth.connect(l) as c:
        c.execute("INSERT INTO dispatch VALUES(?,?,?,?)",env[:4])
    return env

def release(p,l,gate,env,refs):
    # Independent evaluation of exact source-vintage receipt inside the
    # same locked boundary as X435. Source bytes were verified at ingestion.
    def check(c,exp,rec):
        row=c.execute("SELECT body FROM claims WHERE effect=?",(rec[4],)).fetchone()
        if row is None or auth.digest(row[0].encode())!=exp[3]:return False
        req,proposal=json.loads(row[0],object_pairs_hook=no_duplicates)
        mode,key=req
        if mode not in MODES or tuple(key) not in KEYS:return False
        events=c.execute("SELECT release,ingested FROM events ORDER BY seq").fetchall()
        timeline=[(OLD,1),(GAP,0),(NEW,1)]
        if events!=timeline[:len(events)]:return False
        if not events:return False
        truth=expected(refs,len(events)-1,tuple(key),mode)
        if truth["status"]!="answer" or proposal!=truth:return False
        # Current canonical cell must also equal original independent source.
        v=truth["cell"]
        stored=c.execute("SELECT body FROM cells WHERE release=? AND series=? AND month=? AND unit=?",
                         (v["release"],*key)).fetchone()
        return bool(stored and json.loads(stored[0])==v)
    return auth.publish(l,p,gate,tuple(env[:3]),1,env,semantic_check=check)["status"]

def one(parsed,refs,gate):
    counts={arm:Counter() for arm in ("latest","exact","revision")}
    trace=[];old_current=[];old_history=[];stale=[];corrupt=[];n=0; route_cpu=Counter()
    start=time.perf_counter()
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/"p.db";l=Path(tmp)/"l.db";setup(p,l)
        def submit(req,prop):
            nonlocal n
            n+=1;env=issue(p,l,n,req,prop)
            return env,release(p,l,gate,env,refs)
        for stage,date in enumerate((OLD,GAP,NEW)):
            advance(p,date,parsed.get(date))
            for key in KEYS:
                for mode in MODES:
                    truth=expected(refs,stage,key,mode);preds={}
                    for arm in counts:
                        tick=time.process_time();value=propose(p,key,mode,arm);route_cpu[arm]+=time.process_time()-tick
                        preds[arm]=value["status"] if value==truth else "wrong"
                        counts[arm]["correct" if value==truth else "wrong"]+=1
                        if value["status"]=="answer":counts[arm]["answers"]+=1
                        if value["status"]=="answer" and value!=truth:
                            counts[arm]["wrong_answers"]+=1
                    prop=propose(p,key,mode,"revision")
                    if prop["status"]=="answer":
                        env,status=submit((mode,key),prop)
                        if stage==0 and mode=="current":old_current.append((key,env,prop["cell"]["value_tenths"]))
                        if stage==0 and mode=="historical_old":old_history.append(env)
                    else:status=prop["status"]
                    trace.append([stage,list(key),mode,truth["status"],preds,status])
            if stage>0:
                for key,env,oldvalue in old_current:
                    status=release(p,l,gate,env,refs)
                    unchanged=stage==2 and oldvalue==refs[NEW][key]["value_tenths"]
                    stale.append([stage,list(key),status,unchanged])
        historical=[release(p,l,gate,e,refs) for e in old_history]
        for key in KEYS:
            req=("current",key)
            original=expected(refs,2,key,"current")
            for field,value in (("value_tenths",original["cell"]["value_tenths"]+1),
                ("release",OLD),("sha256","0"*64),("base",2017),("status","p"),
                ("series","total"),("month","2026-06"),("unit","bad_unit"),
                ("row","Previous estimates"),("column",original["cell"]["column"]+1)):
                mutation=json.loads(canonical(original));mutation["cell"][field]=value
                assert mutation!=original
                _,status=submit(req,mutation);corrupt.append([list(key),field,status])
        with auth.connect(l) as c:
            settlements=c.execute("SELECT COUNT(*) FROM settled").fetchone()[0]
        sql=Counter(row[-1] for row in trace)
        return dict(counts={k:dict(v) for k,v in counts.items()},trace=trace,stale=stale,corrupt=corrupt,
                    historical=historical,settlements=settlements,decisions=dict(sql),route_cpu_s=dict(route_cpu),wall_s=time.perf_counter()-start)

def audit(run):
    rows=run["trace"]
    if len(rows)!=480 or len({(r[0],tuple(r[1]),r[2]) for r in rows})!=480:return False
    for stage,key,mode,truth,preds,status in rows:
        # Fixed truth status by date and mode; the value itself was checked
        # separately by original source reference and receipt semantic gate.
        if mode=="unspecified":target="ask"
        elif mode=="historical_old":target="answer"
        elif mode=="historical_new":target="answer" if stage==2 else "wait"
        else:target="wait" if stage==1 else "answer"
        if truth!=target or preds["revision"]!=target or status!=("first" if target=="answer" else target):return False
    return (run["settlements"]==240 and len(run["stale"])==80 and
            all(x[2]=="invalid_semantics" for x in run["stale"]) and
            len(run["corrupt"])==400 and all(x[2]=="invalid_semantics" for x in run["corrupt"]) and
            run["historical"]==["replay"]*40)

def summary(source,gate):
    started=time.perf_counter();cpu=time.process_time()
    parsed,refs=verify_sources(source)
    first=one(parsed,refs,gate);second=one(parsed,refs,gate)
    canonical_run=lambda r:{k:v for k,v in r.items() if k not in ("wall_s","route_cpu_s")}
    controls=[]
    for target in ("trace","stale","corrupt","historical"):
        bad=json.loads(canonical(first));bad[target].pop();controls.append(not audit(bad))
    hashes=[digest(canonical_run(r)) for r in (first,second)]
    unchanged=sum(x[3] for x in first["stale"]);changed=40-unchanged
    gates=dict(source=True,decisions=audit(first),repeat=hashes[0]==hashes[1] and audit(second),
        baseline=first["counts"]["revision"].get("correct")==480 and first["counts"]["exact"].get("correct")==440,
        stale_numeric=0<unchanged<40,corruption=all(controls))
    child=resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(first=first,repeat={**{k:second[k] for k in ("wall_s","decisions","settlements","counts")},"sha256":hashes[1]},
        source_manifest={d:[refs[d][k] for k in KEYS] for d in (OLD,NEW)},sha256=hashes[0],changed=changed,unchanged=unchanged,controls=controls,gates=gates,
        full_wall_s=time.perf_counter()-started,parent_cpu_s=time.process_time()-cpu,child_cpu_s=child.ru_utime+child.ru_stime,
        child_peak_rss_kib=child.ru_maxrss,parent_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path);a.add_argument("--gate",type=Path);a.add_argument("--out",type=Path);p=a.parse_args()
    result=summary(p.source,p.gate);p.out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="first"},indent=2))
