"""Coherent as-of requests over actual filed-date metadata in pinned X243 snapshot."""
from __future__ import annotations
import argparse,collections,datetime as dt,hashlib,json,resource,time
from pathlib import Path
from tools.x243_scope_certificate import load,catalog,want,verify_complete,digest,link,ROLES

def request_for(base,row):
    req={k:base[k] for k in ("cik","snapshot","start","end","roles")}
    req.update(accn=row["accn"],filed=row["filed"]);req["id"]=digest(req);return req
def candidate(req,exact):
    links=[]
    for role in req["roles"]:
        candidates=exact.get(want(req,role),[])
        if len({x["value"] for x in candidates})==1:links.append(link(role,min(candidates,key=lambda x:x["ordinal"])))
    return links
def full(links):return len(links)==len(ROLES)
def pkg(req,links):
    return {"request_id":req["id"],"snapshot":req["snapshot"],"links":links} if full(links) else None
def dates(base):
    first=dt.date.fromisoformat(base["filed"]);last=dt.date(2025,12,31)
    return [("initial",first.isoformat()),("plus370",min(first+dt.timedelta(days=370),last).isoformat()),("final",last.isoformat())]
def run(source,out):
    t0=time.perf_counter();rows=load(source);t1=time.perf_counter()
    exact,_,by,bases=catalog(rows);t2=time.perf_counter()
    records=[];counter=collections.Counter()
    for base in bases:
        old=candidate(base,exact)
        candidates=by[(base["cik"],"NetIncomeLoss")]
        for horizon,cut in dates(base):
            eligible={}
            for x in candidates:
                if x["unit"]=="USD" and x["form"]=="10-K" and x["start"]==base["start"] and x["end"]==base["end"] and x["accn"] and x["filed"] and base["end"]<=x["filed"]<=cut:
                    eligible[(x["filed"],x["accn"])]=request_for(base,x)
            reqs=[r for _,r in sorted(eligible.items(),reverse=True)]
            if not reqs:raise ValueError("no eligible filing")
            target=reqs[0];inventories=[(r,candidate(r,exact)) for r in reqs]
            mixed=[]
            for role in base["roles"]:
                for _,links in inventories:
                    x=next((x for x in links if x["role"]==role),None)
                    if x is not None:mixed.append(x);break
            # Naive policies assert output satisfies target; retain actual source accession.
            policies={"cached_original":pkg(target,old),"latest_per_role":pkg(target,mixed),
                      "latest_complete_fallback":next((pkg(target,ls) for _,ls in inventories if full(ls)),None),
                      "coherent_latest":pkg(target,inventories[0][1])}
            counts={}
            for name,p in policies.items():
                counts[name]={"released":p is not None,"valid":p is not None and verify_complete(target,p,rows,exact)}
            scope_stats={}
            for role in target["roles"]:
                vals={r["value"] for r in exact.get(want(target,role),[])}
                scope_stats[role]="missing" if not vals else "unique" if len(vals)==1 else "conflict"
            compare_values={}
            for policy,p in policies.items():
                latest=policies["coherent_latest"]
                if p is not None and latest is not None:
                    v={x["role"]:x["fact"]["value"] for x in p["links"]};w={x["role"]:x["fact"]["value"] for x in latest["links"]}
                    compare_values[policy]=v==w
            counter["queries"]+=1;counter["target_changed"]+=target["accn"]!=base["accn"]
            counter["target_complete"]+=full(inventories[0][1])
            counter["changed_and_complete"]+=target["accn"]!=base["accn"] and full(inventories[0][1])
            records.append({"base":base,"horizon":horizon,"cutoff":cut,"target":target,"eligible_accessions":[r["accn"] for r in reqs],
                "target_scope":scope_stats,"proposals":policies,"decisions":counts,"same_values_as_latest":compare_values})
    t3=time.perf_counter()
    raw=json.dumps(records,sort_keys=True,separators=(",",":")).encode();out.write_bytes(raw)
    print(json.dumps({"source_rows":len(rows),"anchors":len(bases),"counts":dict(counter),"receipt_sha256":hashlib.sha256(raw).hexdigest(),
        "timing_s":{"parse":t1-t0,"index":t2-t1,"requests_and_score":t3-t2},"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("receipt",type=Path);a=p.parse_args();run(a.data,a.receipt)
