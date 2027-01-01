"""Diagnostic only: exact keys and paired intervals, no inferred offset."""
import csv, io, json, resource, re, time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import datetime, timezone
from tools.x620_order_admission import URL, SIZE, MD5, ACTIVITIES, bind
from tools.x621_order_diagnostic import SHA
from tools.x622_order_calendar import interpret
from tools.x623_order_xes import XES, XSIZE, XMD5, DATE, attrs, local, fetch, identity, compare

XSHA="2f05f4cfb196a04fed14082b38e1479b15309e05fec792be6e31fdde7750db8f"
def cs_project(raw):
    rows=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    header=next(rows); b=bind(header)
    out=defaultdict(list)
    for row in rows:
        if len(row)!=len(header):
            raise ValueError("width")
        c,a,s,e=(row[b[k]] for k in ("case","activity","start","end"))
        s,e=interpret(s)[1][1],interpret(e)[1][1]
        if not c.strip() or a not in ACTIVITIES or s is None or e is None or s>e:
            raise ValueError("CSV")
        out[c,a].append((s,e))
    return out

def iso(v):
    if not DATE.fullmatch(v):
        raise ValueError("timestamp")
    return datetime.fromisoformat(v.replace("Z","+00:00"))

def interval(start,end):
    t,v=start
    if t not in ("date","string"):
        return "invalid_start_type",None,None
    try:
        if t=="string" and not DATE.fullmatch(v):
            s=interpret(v)[1][1]
            if s is None:
                return "invalid_start_parse",None,None
        else:
            s=iso(v)
    except ValueError:
        return "invalid_start_parse",None,None
    if (s.utcoffset() is None)!=(end.utcoffset() is None):
        return "mixed_awareness",None,None
    w=(s.replace(tzinfo=None),end.replace(tzinfo=None))
    u=None if s.utcoffset() is None else tuple(x.astimezone(timezone.utc).replace(tzinfo=None) for x in (s,end))
    if (u or w)[0]>(u or w)[1]:
        return "reversed",None,None
    return "valid_aware" if u else "valid_naive",w,u

def xs_project(raw):
    if b"\x00" in raw or re.search(br"<!\s*(?:DOCTYPE|ENTITY)",raw,re.I):
        raise ValueError("unsafe XML")
    root=None; seen=set(); keys=Counter(); types=Counter(); states=Counter()
    out=defaultdict(list)
    for event,node in ET.iterparse(io.BytesIO(raw),events=("start","end")):
        if root is None:
            root=node
            if local(root.tag)!="log": raise ValueError("root")
        if event!="end" or local(node.tag)!="trace": continue
        t,c=attrs(node,{"concept:name"}).get("concept:name",(None,None))
        if t!="string" or not c.strip() or c in seen: raise ValueError("trace")
        seen.add(c)
        for ev in node:
            if local(ev.tag)!="event": continue
            v=attrs(ev,{"concept:name","time:timestamp","lifecycle:transition","start time"})
            t,a=v.get("concept:name",(None,None)); et,e=v.get("time:timestamp",(None,None))
            if t!="string" or a not in ACTIVITIES or et!="date" or v.get("lifecycle:transition")!=("string","complete"):
                raise ValueError("event")
            end=iso(e)
            start=v.get("start time",(None,None))
            types[start[0] if start[0] in ("string","date") else "missing" if start[0] is None else "other"]+=1
            state,w,u=interval(start,end)
            states[state]+=1; keys[c,a]+=1
            out[c,a].append((w,u))
        root.remove(node); node.clear()
    return keys,out,dict(trace_count=len(seen),start_types=dict(types),interval_states=dict(states))

def hist(counter):
    top=sorted(counter.items(),key=lambda x:(-x[1],x[0]))[:5]
    return dict(top=[[k,v] for k,v in top],other=sum(counter.values())-sum(v for k,v in top),total=sum(counter.values()))

def audit(c,x):
    cs=cs_project(c); ck=Counter({k:len(v) for k,v in cs.items()})
    xk,xs,shape=xs_project(x)
    ci=Counter((k,*row) for k,rows in cs.items() for row in rows)
    wi=Counter((k,*w) for k,rows in xs.items() for w,u in rows if w is not None)
    ui=Counter((k,*u) for k,rows in xs.items() for w,u in rows if u is not None)
    cc={k[0] for k in ck}; xc={k[0] for k in xk}
    singleton={k for k in ck.keys() & xk.keys() if ck[k]==xk[k]==1}
    hs={name:Counter() for name in ("start_wall","end_wall","duration_wall","duration_utc")}
    eligible=0
    for k in singleton:
        s,e=cs[k][0]; w,u=xs[k][0]
        if w is None: continue
        eligible+=1
        for name,delta in (("start_wall",w[0]-s),("end_wall",w[1]-e),("duration_wall",(w[1]-w[0])-(e-s))):
            hs[name][delta.total_seconds()]+=1
        if u: hs["duration_utc"][((u[1]-u[0])-(e-s)).total_seconds()]+=1
    comparisons={"wall":compare(ci,wi),"utc_candidate":compare(ci,ui)}
    n,m=sum(ck.values()),sum(xk.values())
    return dict(csv_dimensions=[n,len(cc),len({k[1] for k in ck})],
      xes_dimensions=[m,len(xc),len({k[1] for k in xk})],case_overlap=len(cc&xc),
      key_comparison=compare(ck,xk),shape=shape,valid_wall=sum(wi.values()),valid_utc=sum(ui.values()),
      interval_comparisons=comparisons,singleton_keys=len(singleton),eligible_singletons=eligible,
      unavailable_singletons=len(singleton)-eligible,delta_histograms={k:hist(v) for k,v in hs.items()},admission="HOLD")

def main():
    start,cpu=time.monotonic(),time.process_time()
    c,x=fetch(URL,SIZE),fetch(XES,XSIZE); ci,xi=identity(c),identity(x)
    ok=ci==dict(bytes=SIZE,md5=MD5,sha256=SHA) and xi==dict(bytes=XSIZE,md5=XMD5,sha256=XSHA)
    r=dict(csv_identity=ci,xes_identity=xi,gates=[ok,False,False,False,False,False])
    if ok:
        try:
            a=audit(c,x); r["audit"]=a
            n,m=a["csv_dimensions"][0],a["xes_dimensions"][0]
            sh=a["shape"]; comps=a["interval_comparisons"]
            cons=sum(sh["start_types"].values())==sum(sh["interval_states"].values())==m and all(
                p["overlap"]+p["csv_only"]==n and p["overlap"]+p["xes_only"]==a["valid_"+arm]
                for p,arm in ((comps["wall"],"wall"),(comps["utc_candidate"],"utc")))
            r["gates"][1:]=[a["csv_dimensions"]==a["xes_dimensions"]==[63836,10000,8] and sh["trace_count"]==10000,
                a["key_comparison"]["exact"],cons,a==audit(c,x),a["valid_wall"]==m and any(p["exact"] for p in comps.values())]
        except (ValueError,ET.ParseError,csv.Error,UnicodeError,StopIteration) as exc:
            r["hold_reason"]=type(exc).__name__
    r.update(cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    print(json.dumps(r,indent=2))
if __name__=="__main__": main()
