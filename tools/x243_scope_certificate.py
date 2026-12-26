"""Verify scope and completeness of a fixed SEC companyfacts request inventory."""
from __future__ import annotations
import argparse,collections,datetime as dt,hashlib,json,resource,time
from decimal import Decimal
from pathlib import Path

SOURCES={
"0000789019":"8c1903c041f5c27e86ed15f37debb1f41882b7904bba129ef9edc76478b1e8ea",
"0000320193":"f085735b4d08fb116ade18d24247ffabe11df8eb52eae6556b165831f15ef1ad",
"0000051143":"8f580c3d1b6b9b0ed42ce362faba8484c1892d49c511db4e10974665ea134d7b",
"0000104169":"05aff527f9a1343daa31292b3747885b9dc4dade59223c65e2e142698f9fe93b"}
ROLES={
"Assets":("USD",False),"LiabilitiesAndStockholdersEquity":("USD",False),
"CashAndCashEquivalentsAtCarryingValue":("USD",False),"NetIncomeLoss":("USD",True),
"NetCashProvidedByUsedInOperatingActivities":("USD",True),
"WeightedAverageNumberOfDilutedSharesOutstanding":("shares",True)}
def canonical(v):
    s=format(Decimal(str(v)),"f")
    return s.rstrip("0").rstrip(".") if "." in s else s
def digest(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def load(directory):
    rows={}
    for cik,sha in sorted(SOURCES.items()):
        raw=(directory/f"CIK{cik}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==sha, "source snapshot mismatch"
        d=json.loads(raw,parse_float=Decimal);assert int(d["cik"])==int(cik)
        for tag,meta in sorted(d["facts"].get("us-gaap",{}).items()):
            for unit,obs in sorted(meta["units"].items()):
                for i,x in enumerate(obs):
                    if "val" not in x or not isinstance(x["val"],(int,Decimal)):continue
                    row={"cik":cik,"taxonomy":"us-gaap","tag":tag,"unit":unit,"ordinal":i,
                         "accn":x.get("accn"),"filed":x.get("filed"),"form":x.get("form"),
                         "end":x.get("end"),"start":x.get("start"),
                         "start_state":"PRESENT" if "start" in x and x["start"] is not None else ("UNKNOWN" if "start" in x else "NOT_APPLICABLE"),
                         "value":canonical(x["val"]),"snapshot":sha}
                    row["id"]=f"{cik}|us-gaap|{tag}|{unit}|{i}"
                    rows[row["id"]]=row
    return rows
def anchor_ok(r):
    if r["tag"]!="NetIncomeLoss" or r["unit"]!="USD" or r["form"]!="10-K" or not r["accn"]:return False
    try:
        end,start,filed=map(dt.date.fromisoformat,(r["end"],r["start"],r["filed"]))
    except (ValueError,TypeError):return False
    return 2017<=end.year<=2024 and 330<=(end-start).days<=400 and 0<=(filed-end).days<=180 and filed<dt.date(2026,1,1)
def scope_key(r):
    return tuple(r[k] for k in ("cik","snapshot","taxonomy","tag","unit","accn","filed","form","end","start","start_state"))
def want(req,tag):
    unit,duration=ROLES[tag]
    return (req["cik"],req["snapshot"],"us-gaap",tag,unit,req["accn"],req["filed"],"10-K",
            req["end"],req["start"] if duration else None,"PRESENT" if duration else "NOT_APPLICABLE")
def catalog(rows):
    exact=collections.defaultdict(list);numeric=collections.defaultdict(set);by=collections.defaultdict(list);anchors=collections.defaultdict(list)
    for r in rows.values():
        exact[scope_key(r)].append(r)
        numeric[r["cik"]].add(r["value"])
        by[(r["cik"],r["tag"])].append(r)
        if anchor_ok(r):anchors[(r["cik"],r["end"][:4])].append(r)
    requests=[]
    for key,m in sorted(anchors.items()):
        # Stable sorts permit exact latest-end / earliest rest ordering.
        a=sorted(sorted(m,key=lambda r:(r["filed"],r["accn"],r["start"],r["ordinal"])),key=lambda r:r["end"],reverse=True)[0]
        req={k:a[k] for k in ("cik","snapshot","accn","filed","start","end")}
        req["roles"]=sorted(ROLES);req["id"]=digest(req);requests.append(req)
    return exact,numeric,by,requests
def link(role,row):
    return {"role":role,"fact":dict(row)}
def proposals(req, exact,by,rows):
    clean=[];missing=[];conflict=[]
    for role in req["roles"]:
        found=exact.get(want(req,role),[])
        if not found:missing.append(role)
        elif len({x["value"] for x in found})!=1:conflict.append(role)
        else:clean.append(link(role,min(found,key=lambda r:r["ordinal"])))
    def pkg(kind,links,snapshot=None):
        return {"variant":kind,"request_id":req["id"],"snapshot":req["snapshot"] if snapshot is None else snapshot,"links":links}
    yield pkg("canonical",clean)
    if not clean:return
    yield pkg("omit",clean[1:])
    yield pkg("duplicate",clean+[clean[0]])
    yield pkg("unknown_instant_start",[{"role":x["role"],"fact":dict(x["fact"],start_state="UNKNOWN")} if i==next((j for j,y in enumerate(clean) if not ROLES[y["role"]][1]),-1) else x for i,x in enumerate(clean)]) if any(not ROLES[x["role"]][1] for x in clean) else None
    if any(ROLES[x["role"]][1] for x in clean):
        j=next(j for j,y in enumerate(clean) if ROLES[y["role"]][1])
        yield pkg("na_duration_start",[{"role":x["role"],"fact":dict(x["fact"],start_state="NOT_APPLICABLE",start=None)} if i==j else x for i,x in enumerate(clean)])
    r=clean[0]["fact"];yield pkg("wrong_value",[link(clean[0]["role"],dict(r,value=canonical(Decimal(r["value"])+1)))]+clean[1:])
    yield pkg("stale_snapshot",clean,"0"*64)
    yield pkg("wrong_ordinal",[link(clean[0]["role"],dict(r,ordinal=r["ordinal"]+1))]+clean[1:])
    def mutation(kind,predicate,candidates):
        for i,x in enumerate(clean):
            candidates_for_role=sorted((a for a in candidates(x) if predicate(x,a)),key=lambda a:a["id"])
            if candidates_for_role:
                return pkg(kind,clean[:i]+[link(x["role"],candidates_for_role[0])]+clean[i+1:])
        return None
    local=lambda x:by[(req["cik"],x["role"])]
    same_period=lambda x,a: a["accn"]==req["accn"] and a["end"]==req["end"]
    all_roles=[r for role in sorted(ROLES) for r in by.get((req["cik"],role),[])]
    yield mutation("same_value_wrong_tag",lambda x,a: a["tag"]!=x["role"] and a["unit"]==x["fact"]["unit"] and a["value"]==x["fact"]["value"] and same_period(x,a),lambda x:all_roles)
    yield mutation("different_tag_unit",lambda x,a: a["tag"]!=x["role"] and a["unit"]!=x["fact"]["unit"] and same_period(x,a),lambda x:all_roles)
    yield mutation("wrong_period",lambda x,a:a["accn"]==req["accn"] and a["unit"]==x["fact"]["unit"] and a["end"]!=req["end"],local)
    yield mutation("same_value_wrong_accession",lambda x,a:a["accn"]!=req["accn"] and a["unit"]==x["fact"]["unit"] and a["end"]==x["fact"]["end"] and a["start"]==x["fact"]["start"] and a["value"]==x["fact"]["value"],local)
def verify_membership(req,pkg,numeric):
    return bool(pkg["links"]) and all(x["fact"]["value"] in numeric[req["cik"]] for x in pkg["links"])
def verify_link(req,pkg,rows):
    if pkg["request_id"]!=req["id"] or pkg["snapshot"]!=req["snapshot"] or not pkg["links"]:return False
    for x in pkg["links"]:
        role,f=x["role"],x["fact"]
        if role not in ROLES or rows.get(f["id"])!=f or scope_key(f)!=want(req,role):return False
    return True
def verify_complete(req,pkg,rows,exact):
    if not verify_link(req,pkg,rows):return False
    if collections.Counter(x["role"] for x in pkg["links"])!=collections.Counter(req["roles"]):return False
    return all(len({r["value"] for r in exact.get(want(req,role),[])})==1 for role in req["roles"])
def run(source,receipt):
    t0=time.perf_counter();rows=load(source);t1=time.perf_counter()
    exact,numeric,by,requests=catalog(rows);t2=time.perf_counter()
    generated=[];census=[]
    for req in requests:
        missing=[];conflict=[]
        for role in req["roles"]:
            vals={r["value"] for r in exact.get(want(req,role),[])}
            if not vals:missing.append(role)
            elif len(vals)>1:conflict.append(role)
        census.append({"request":req,"missing":missing,"conflict":conflict})
        for pkg in proposals(req,exact,by,rows):
            if pkg is not None:generated.append((req,pkg))
    t3=time.perf_counter()
    receipts=[];times=collections.defaultdict(float);byvariant=collections.Counter()
    names=("membership","link","complete")
    for req,pkg in generated:
        decisions={}
        for name,fn,args in ((names[0],verify_membership,(req,pkg,numeric)),
                             (names[1],verify_link,(req,pkg,rows)),
                             (names[2],verify_complete,(req,pkg,rows,exact))):
            start=time.perf_counter();decisions[name]=fn(*args);times[name]+=time.perf_counter()-start
        receipts.append({"request":req,"proposal":pkg,"decisions":decisions})
        byvariant[pkg["variant"]]+=1
    t4=time.perf_counter()
    bundle={"census":census,"receipts":receipts}
    receipt.write_text(json.dumps(bundle,sort_keys=True,separators=(",",":")))
    print(json.dumps({"rows":len(rows),"anchors":len(requests),"missing_anchor_years":32-len(requests),"source_missing_requests":sum(bool(x["missing"]) for x in census),
                      "source_conflicting_requests":sum(bool(x["conflict"]) for x in census),"source_complete_requests":sum(not x["missing"] and not x["conflict"] for x in census),
                      "variant_counts":dict(byvariant),"proposals":len(receipts),"receipt_sha256":hashlib.sha256(receipt.read_bytes()).hexdigest(),
                      "timing_s":{"parse":t1-t0,"index":t2-t1,"generate":t3-t2,"all_policies":t4-t3,**times},
                      "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("receipt",type=Path);a=p.parse_args();run(a.data,a.receipt)
