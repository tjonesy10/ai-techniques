"""Same-source timestamp projection comparison, never an admission decision."""
import csv, hashlib, io, json, re, resource, time, urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from tools.x620_order_admission import URL, SIZE, MD5, ACTIVITIES, bind
from tools.x621_order_diagnostic import SHA
from tools.x622_order_calendar import interpret

XES = "https://zenodo.org/api/records/22641859/files/event_log-10000-orders.xes/content"
XSIZE, XMD5 = 32710718, "b452fdf2f5ffc7d912986bda93c4205f"
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})?")
OPTIONAL = {"start_timestamp","time:start","start time","end time"}

def csv_projection(raw):
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(rows)
    b = bind(header)
    starts, ends = Counter(), Counter()
    for row in rows:
        if len(row) != len(header):
            raise ValueError("width")
        c,a,s,e = (row[b[k]] for k in ("case","activity","start","end"))
        s,e = interpret(s)[1][1], interpret(e)[1][1]
        if not c.strip() or a not in ACTIVITIES or s is None or e is None or s > e:
            raise ValueError("CSV projection")
        starts[c,a,s] += 1
        ends[c,a,e] += 1
    return starts, ends

def local(tag):
    return tag.rsplit("}",1)[-1]

def attrs(node, keys):
    result = {}
    for child in node:
        k = child.get("key")
        if k in keys:
            if k in result or "value" not in child.attrib:
                raise ValueError("duplicate or missing attribute")
            result[k] = (local(child.tag), child.attrib["value"])
    return result

def xes_projection(raw):
    if b"\x00" in raw or re.search(br"<!\s*(?:DOCTYPE|ENTITY)",raw,re.I):
        raise ValueError("unsafe XML syntax")
    wall, utc, life, offsets, optional = (Counter() for _ in range(5))
    cases, activities = set(), set()
    root = None
    for event, node in ET.iterparse(io.BytesIO(raw),events=("start","end")):
        if root is None:
            root = node
            if local(root.tag) != "log":
                raise ValueError("root")
        if event != "end" or local(node.tag) != "trace":
            continue
        t,c = attrs(node,{"concept:name"}).get("concept:name",(None,None))
        if t != "string" or not c.strip() or c in cases:
            raise ValueError("trace identity")
        cases.add(c)
        for ev in node:
            if local(ev.tag) != "event":
                continue
            v = attrs(ev,{"concept:name","time:timestamp","lifecycle:transition"} | OPTIONAL)
            t,a = v.get("concept:name",(None,None))
            dt,stamp = v.get("time:timestamp",(None,None))
            if t != "string" or a not in ACTIVITIES or dt != "date" or not DATE.fullmatch(stamp):
                raise ValueError("event projection")
            d = datetime.fromisoformat(stamp.replace("Z","+00:00"))
            activities.add(a)
            wall[c,a,d.replace(tzinfo=None)] += 1
            off = d.utcoffset()
            offsets["absent" if off is None else str(int(off.total_seconds()/60))] += 1
            if off is not None:
                utc[c,a,d.astimezone(timezone.utc).replace(tzinfo=None)] += 1
            lt,lv = v.get("lifecycle:transition",(None,None))
            life[lv if lt=="string" and lv in {"start","complete"} else "absent" if lt is None else "other"] += 1
            for k in OPTIONAL & v.keys():
                optional[k] += 1
        root.remove(node)
        node.clear()
    return wall,utc,dict(cases=len(cases),activities=len(activities),lifecycle=dict(life),
                         offsets=dict(offsets),optional_date_key_presence=dict(optional))

def dimensions(c):
    return [sum(c.values()),len({k[0] for k in c}),len({k[1] for k in c})]

def compare(a,b):
    overlap = sum((a&b).values())
    n,m = sum(a.values()),sum(b.values())
    return dict(overlap=overlap,csv_only=n-overlap,xes_only=m-overlap,
                csv_duplicates=n-len(a),xes_duplicates=m-len(b),
                exact=n==m==overlap)

def audit(csv_raw,xes_raw):
    s,e = csv_projection(csv_raw)
    w,u,shape = xes_projection(xes_raw)
    pairs = {"start_wall":compare(s,w),"end_wall":compare(e,w)}
    if sum(u.values())==sum(w.values()):
        pairs.update(start_utc_candidate=compare(s,u),end_utc_candidate=compare(e,u))
    return dict(csv_dimensions=dimensions(s),xes_dimensions=dimensions(w),shape=shape,comparisons=pairs,admission="HOLD")

def fetch(url,size):
    with urllib.request.urlopen(url,timeout=60) as r:
        return r.read(size+1)

def identity(raw):
    return dict(bytes=len(raw),md5=hashlib.md5(raw).hexdigest(),sha256=hashlib.sha256(raw).hexdigest())

def main():
    start,cpu=time.monotonic(),time.process_time()
    c,x=fetch(URL,SIZE),fetch(XES,XSIZE)
    ci,xi=identity(c),identity(x)
    ok=ci==dict(bytes=SIZE,md5=MD5,sha256=SHA) and (xi["bytes"],xi["md5"])==(XSIZE,XMD5)
    result=dict(csv_identity=ci,xes_identity=xi,gates=[ok,False,False,False,False,False])
    if ok:
        try:
            a=audit(c,x)
            result["audit"]=a
            n,m=a["csv_dimensions"][0],a["xes_dimensions"][0]
            result["gates"][1:]=[True,a["csv_dimensions"]==a["xes_dimensions"]==[63836,10000,8],
              all(p["overlap"]+p["csv_only"]==n and p["overlap"]+p["xes_only"]==m for p in a["comparisons"].values()),
              a==audit(c,x),any(p["exact"] for p in a["comparisons"].values())]
        except (ValueError,ET.ParseError,csv.Error,UnicodeError,StopIteration) as err:
            result["hold_reason"]=type(err).__name__
    result.update(cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
