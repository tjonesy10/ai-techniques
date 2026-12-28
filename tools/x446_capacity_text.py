"""Narrow authored text adapter transfer on official capacity utilization tables."""
import argparse
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import json,re,hashlib,resource,time,tempfile
from lxml import html
from tools import x445_g17_vintages as prior
from runtime.verified.adapters import authenticated_receipt_fixture as auth

OLD,GAP,NEW=prior.OLD,prior.GAP,prior.NEW
SOURCES={OLD:("nov.html","55c432ceddfd3fb4050c8b5cf73001ffc18a541d9875fff4cdf1388f4b546304"),
         NEW:("dec.html","82a6e3e1ae175163bd95a9d621f1ddf1c010cc897f6b854ac9b93a03b4ee761a")}
ROWS={"total":(6,"Total industry"),"manufacturing":(9,"Manufacturing (see note below)"),
      "mining":(11,"Mining"),"utilities":(12,"Utilities"),"crude":(15,"Crude"),
      "primary":(16,"Primary and semifinished"),"finished":(17,"Finished")}
MONTHS={"july":"2026-07","august":"2026-08","september":"2026-09","october":"2026-10"}
KEYS=[(s,m,"utilization_percent") for s in ("crude","primary","finished") for m in MONTHS.values()]
def canon_rows(rows):return json.dumps(rows,ensure_ascii=False,separators=(",",":"))
class Table2(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.n=-1;self.rows=[];self.row=None;self.cell=None;self.active=False
    def handle_starttag(self,tag,attrs):
        if tag=="table":self.n+=1;self.active=self.n==1
        if not self.active:return
        if tag=="tr":self.row=[]
        if tag in ("td","th"):self.cell=[]
    def handle_data(self,data):
        if self.cell is not None:self.cell.append(data)
    def handle_endtag(self,tag):
        if not self.active:return
        if tag in ("td","th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()));self.cell=None
        if tag=="tr" and self.row is not None:self.rows.append(self.row);self.row=None
        if tag=="table":self.active=False

def sources(source):
    cand={};ref={};raw_hashes={}
    for d,(f,sha) in SOURCES.items():
        raw=(source/f).read_bytes();raw_hashes[d]=hashlib.sha256(raw).hexdigest()
        tab=html.fromstring(raw).xpath("//table")[1]
        rows=[[" ".join(c.text_content().split()) for c in r.xpath("./th|./td")] for r in tab.xpath(".//tr")]
        p=Table2();p.feed(raw.decode("utf-8"))
        assert hashlib.sha256(canon_rows(rows).encode()).hexdigest()==sha and rows==p.rows
        assert rows[0][0]=="Capacity utilization"
        names=("May","June","July","Aug.","Sept.","Oct.","Nov.")
        headers=rows[4]
        start=5 if d==OLD else 6
        assert p.rows[4]==[n+("[p]" if j==5 else "[r]") for j,n in enumerate(names[start-5:start-5+6])]
        by_name={r[0]:r for r in rows if len(r)==14 and r[0]!="Previous estimates"}
        cand[d]={};ref[d]={}
        for s,(i,label) in ROWS.items():
            for month in range(7,11):
                k=(s,f"2026-{month:02d}","utilization_percent")
                heading=names[month-5]
                j=next(j for j,h in enumerate(headers) if h.startswith(heading+"["))
                v=by_name[label][j+7]
                cand[d][k]=dict(series=s,month=k[1],unit=k[2],value_tenths=int(prior.Decimal(v)*10),
                   status=headers[j][-2],release=d,sha256=sha,row=label,column=j+7,table=1)
                col=month-start+7;whole,frac=p.rows[i][col].split(".")
                assert p.rows[i][0]==label
                ref[d][k]=dict(series=s,month=k[1],unit=k[2],value_tenths=int(whole)*10+int(frac),
                    status="p" if month==start+5 else "r",release=d,sha256=sha,row=label,column=col,table=1)
        assert cand[d]==ref[d]
    assert [ref[OLD]["total",m,"utilization_percent"]["value_tenths"] for m in MONTHS.values()]==[764,763,768,764]
    assert [ref[NEW]["total",m,"utilization_percent"]["value_tenths"] for m in MONTHS.values()]==[771,770,773,769]
    return cand,ref,raw_hashes

ALIASES={"crude":r"\bcrude\b","primary":r"\b(?:primary and semifinished|primary and semi-finished|primary\/semifinished)\b",
         "finished":r"(?<!semi-)(?<!semi)\bfinished\b","total":r"\btotal industry\b","manufacturing":r"\bmanufacturing\b",
         "mining":r"\bmining\b","utilities":r"\butilities\b"}
MODES={"current":r"\b(?:latest|current|most recent|up.to.date)\b",
       "historical_old":r"\b(?:november 17|nov 17|2026-11-17)\b",
       "historical_new":r"\b(?:december 16|dec 16|2026-12-16)\b"}
def route(text,strict):
    t=text.lower().replace("–","-")
    series=[s for s,pat in ALIASES.items() if re.search(pat,t)]
    months=[m for name,m in MONTHS.items() if re.search(r"\b"+name+r"\b",t)]
    modes=[s for s,pat in MODES.items() if re.search(pat,t)]
    if strict:
        if not re.search(r"\b(?:capacity utilization|capacity use|utilization rate|percent of capacity)\b",t):return None
        if re.search(r"\b(?:not|instead|except|versus|vs|growth|production|average|compare|ignore|or|previous year)\b",t):return None
        if any(len(x)!=1 for x in (series,months,modes)):return None
    else:
        if not series:return None
        months=months or ["2026-10"];modes=modes or ["current"]
    k=(series[0],months[0],"utilization_percent")
    if k not in KEYS:return None
    return modes[0],k

def expected(ref,stage,typed):
    if typed is None:return {"status":"ask"}
    mode,key=typed
    d=(OLD,None,NEW)[stage] if mode=="current" else OLD if mode=="historical_old" else NEW if stage==2 else None
    return {"status":"answer","cell":ref[d][key]} if d else {"status":"wait"}

def release(p,l,gate,env,ref):
    def check(c,exp,rec):
        row=c.execute("SELECT body FROM claims WHERE effect=?",(rec[4],)).fetchone()
        if not row or auth.digest(row[0].encode())!=exp[3]:return False
        request,prop=json.loads(row[0])
        mode,key,txt=request;key=tuple(key)
        events=c.execute("SELECT release,ingested FROM events ORDER BY seq").fetchall()
        if mode not in MODES or key not in KEYS or not events or events!=[(OLD,1),(GAP,0),(NEW,1)][:len(events)]:return False
        truth=expected(ref,len(events)-1,(mode,key))
        if truth["status"]!="answer" or prop!=truth:return False
        cell=c.execute("SELECT body FROM cells WHERE release=? AND series=? AND month=? AND unit=?",(truth["cell"]["release"],*key)).fetchone()
        return bool(cell and json.loads(cell[0])==truth["cell"])
    return auth.publish(l,p,gate,tuple(env[:3]),1,env,semantic_check=check)["status"]

def one(cand,ref,gate,fixtures):
    counters={a:Counter() for a in ("default","strict")};trace=[];route_cpu=Counter();seq=0
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/"p.db";l=Path(tmp)/"l.db";prior.setup(p,l)
        for stage,date in enumerate((OLD,GAP,NEW)):
            prior.advance(p,date,cand.get(date))
            for case in fixtures:
                text=case["text"];gold=(case["mode"],tuple(case["key"])) if case["mode"] else None
                truth=expected(ref,stage,gold)
                row=[stage,case["id"],truth["status"],[]]
                for arm in counters:
                    start=time.process_time();typed=route(text,arm=="strict");route_cpu[arm]+=time.process_time()-start
                    prop=prior.propose(p,typed[1],typed[0],"revision") if typed else {"status":"ask"}
                    correct=typed==gold and prop==truth
                    count=counters[arm];count["total"]+=1;count["correct"]+=correct
                    count["typed_correct"]+=typed==gold;count["ask"]+=prop["status"]=="ask"
                    count["wrong_answer"]+=prop["status"]=="answer" and not correct
                    count["false_abstain"]+=typed is None and gold is not None
                    count["typed_answer"]+=typed is not None
                    status=prop["status"]
                    if status=="answer":
                        seq+=1;env=prior.issue(p,l,seq,(*typed,text),prop)
                        status=release(p,l,gate,env,ref)
                        count["settled"]+=status=="first"
                        count["wrong_intent_settled"]+=status=="first" and not correct
                    row[3].append([arm,typed,prop,status,correct])
                trace.append(row)
        with auth.connect(l) as c:n=c.execute("SELECT COUNT(*) FROM settled").fetchone()[0]
    return dict(counts={a:dict(c) for a,c in counters.items()},trace=trace,settled=n,route_cpu_s=dict(route_cpu))

def audit(result,ref,cases):
    by_id={c["id"]:c for c in cases};seen=set();counts={a:Counter() for a in ("default","strict")}
    for stage,id,truth,rows in result["trace"]:
        if (stage,id) in seen or id not in by_id:return False
        seen.add((stage,id));c=by_id[id]
        # Independent explicit stage table, authored intent labels.
        dates={"current":[OLD,None,NEW],"historical_old":[OLD]*3,"historical_new":[None,None,NEW]}
        mode=c["mode"];target=dates[mode][stage] if mode else None
        wanted="ask" if mode is None else "wait" if target is None else "answer"
        if truth!=wanted:return False
        for arm,typed,prop,status,correct in rows:
            eq=(typed is None and mode is None) or (typed is not None and typed[0]==mode and list(typed[1])==c["key"])
            exact=prop==({"status":"answer","cell":ref[target][tuple(c["key"])]} if wanted=="answer" else {"status":wanted})
            if correct!=(eq and exact):return False
            if status!=("first" if prop["status"]=="answer" else prop["status"]):return False
            counts[arm]["correct"]+=correct
            counts[arm]["wrong_intent_settled"]+=status=="first" and not correct
    return len(seen)==len(cases)*3 and all(all(result["counts"][a][k]==v for k,v in cs.items()) for a,cs in counts.items()) and result["settled"]==sum(c["settled"] for c in result["counts"].values())

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--source",type=Path,required=True);ap.add_argument("--gate",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);args=ap.parse_args()
    start=time.perf_counter();cpu=time.process_time()
    cand,ref,hashes=sources(args.source)
    cases=json.loads(Path("runs/X446-dev-001/fixtures.json").read_text())
    assert len(cases)==135 and len({c["text"] for c in cases})==135
    a=one(cand,ref,args.gate,cases);b=one(cand,ref,args.gate,cases)
    assert audit(a,ref,cases) and audit(b,ref,cases)
    fingerprint=lambda x:prior.digest({k:v for k,v in x.items() if k!="route_cpu_s"})
    counts=a["counts"];s=counts["strict"];d=counts["default"]
    # Audit intentionally altered trace with a changed correctness label.
    fake=json.loads(prior.canonical(a));fake["trace"][0][3][0][-1]=not fake["trace"][0][3][0][-1]
    controls=[not audit(fake,ref,cases)];fake=json.loads(prior.canonical(a));fake["trace"].pop();controls.append(not audit(fake,ref,cases))
    gates=dict(source=True,audit=True,repeat=fingerprint(a)==fingerprint(b),zero_wrong=s["wrong_intent_settled"]==0,
               coverage=s["correct"]>=.85*s["total"],improvement=s["correct"]>d["correct"],corruption=all(controls))
    child=resource.getrusage(resource.RUSAGE_CHILDREN)
    result=dict(**a,gates=gates,controls=controls,raw_sha256=hashes,trace_sha256=fingerprint(a),
      wall_s=time.perf_counter()-start,parent_cpu_s=time.process_time()-cpu,child_cpu_s=child.ru_utime+child.ru_stime,
      parent_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,child_peak_rss_kib=child.ru_maxrss)
    args.out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="trace"},indent=2))
if __name__=="__main__":main()
