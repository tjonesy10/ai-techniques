"""Independent SQLite census and receipt challenge; no candidate implementation import."""
import argparse,collections,copy,hashlib,json,sqlite3
from decimal import Decimal
from pathlib import Path

FILES={"0000789019":"8c1903c041f5c27e86ed15f37debb1f41882b7904bba129ef9edc76478b1e8ea",
"0000320193":"f085735b4d08fb116ade18d24247ffabe11df8eb52eae6556b165831f15ef1ad",
"0000051143":"8f580c3d1b6b9b0ed42ce362faba8484c1892d49c511db4e10974665ea134d7b",
"0000104169":"05aff527f9a1343daa31292b3747885b9dc4dade59223c65e2e142698f9fe93b"}
INSTANT={"Assets","LiabilitiesAndStockholdersEquity","CashAndCashEquivalentsAtCarryingValue"}
DURATION={"NetIncomeLoss","NetCashProvidedByUsedInOperatingActivities","WeightedAverageNumberOfDilutedSharesOutstanding"}
ROLES=sorted(INSTANT|DURATION)
def canon(v):
    d=Decimal(str(v));out=f"{d:f}"
    if "." in out:
        whole,frac=out.split(".");frac=frac.rstrip("0");out=whole+"."+frac if frac else whole
    return out
def require(condition,message):
    if not condition:raise ValueError(message)
def make_db(directory):
    db=sqlite3.connect(":memory:");db.row_factory=sqlite3.Row
    db.execute("CREATE TABLE f (id TEXT PRIMARY KEY,cik TEXT, tag TEXT, unit TEXT, ordinal INTEGER, accn TEXT, filed TEXT, form TEXT, end TEXT, start TEXT, start_state TEXT, value TEXT, snapshot TEXT)")
    for cik,sha in FILES.items():
        raw=(directory/f"CIK{cik}.json").read_bytes()
        require(hashlib.sha256(raw).hexdigest()==sha,"source mismatch")
        doc=json.loads(raw,parse_float=Decimal);require(int(doc["cik"])==int(cik),"CIK")
        def tuples():
            for tag,meta in doc["facts"]["us-gaap"].items():
                for unit,entries in meta["units"].items():
                    for i,x in enumerate(entries):
                        if not isinstance(x.get("val"),(int,Decimal)):continue
                        yield (f"{cik}|us-gaap|{tag}|{unit}|{i}",cik,tag,unit,i,x.get("accn"),x.get("filed"),x.get("form"),x.get("end"),x.get("start"),
                               ("NOT_APPLICABLE" if "start" not in x else "UNKNOWN" if x["start"] is None else "PRESENT"),canon(x["val"]),sha)
        db.executemany("INSERT INTO f VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",tuples())
    db.executescript("CREATE INDEX fs ON f(cik,tag,unit,accn,filed,form,end,start,start_state); CREATE INDEX fv ON f(cik,value);")
    return db
def requests(db):
    q="""SELECT * FROM (
       SELECT *,ROW_NUMBER() OVER (PARTITION BY cik,substr(end,1,4) ORDER BY end DESC,filed,accn,start,ordinal) as n
       FROM f WHERE tag='NetIncomeLoss' AND unit='USD' AND form='10-K' AND accn IS NOT NULL AND accn!=''
       AND substr(end,1,4) BETWEEN '2017' AND '2024'
       AND julianday(end)-julianday(start) BETWEEN 330 AND 400
       AND julianday(filed)-julianday(end) BETWEEN 0 AND 180
       AND filed<'2026-01-01') WHERE n=1 ORDER BY cik,end"""
    rqs={}
    for r in db.execute(q):
        a={k:r[k] for k in ("cik","snapshot","accn","filed","start","end")};a["roles"]=ROLES
        a["id"]=hashlib.sha256(json.dumps(a,sort_keys=True,separators=(",",":")).encode()).hexdigest();rqs[a["id"]]=a
    return rqs
def scope_rows(db,req,role):
    if role not in ROLES:return []
    start=req["start"] if role in DURATION else None
    unit="shares" if role=="WeightedAverageNumberOfDilutedSharesOutstanding" else "USD"
    state="PRESENT" if role in DURATION else "NOT_APPLICABLE"
    return list(db.execute("""SELECT * FROM f WHERE cik=? AND tag=? AND unit=? AND accn=? AND filed=? AND form='10-K'
                              AND end=? AND start IS ? AND start_state=? AND snapshot=? ORDER BY ordinal""",
                           (req["cik"],role,unit,req["accn"],req["filed"],req["end"],start,state,req["snapshot"])))
def raw_fact(row):
    return {**dict(row),"taxonomy":"us-gaap"}
def validate(db,bundle):
    all_req=requests(db);seen_req=set();records=collections.defaultdict(dict);census={}
    source_counts=collections.Counter()
    for e in bundle["census"]:
        req=e["request"];rid=req["id"]
        require(rid not in seen_req and all_req.get(rid)==req,"request identity")
        seen_req.add(rid)
        ds={role:scope_rows(db,req,role) for role in ROLES}
        missing=[role for role,rs in ds.items() if not rs]
        conflicts=[role for role,rs in ds.items() if len({r["value"] for r in rs})>1]
        require(e["missing"]==missing and e["conflict"]==conflicts,"scope census")
        clean=[{"role":role,"fact":raw_fact(rs[0])} for role,rs in ds.items() if rs and len({r["value"] for r in rs})==1]
        census[rid]=(ds,clean,missing,conflicts)
        source_counts["missing_requests"]+=bool(missing);source_counts["conflicting_requests"]+=bool(conflicts);source_counts["complete_requests"]+=not missing and not conflicts
    require(seen_req==set(all_req),"missing anchor")
    scores={p:collections.Counter() for p in ("membership","link","complete")}
    breakdown=collections.defaultdict(lambda:collections.Counter())
    for e in bundle["receipts"]:
        req=e["request"];rid=req["id"];pkg=e["proposal"];kind=pkg["variant"]
        require(all_req.get(rid)==req and rid==pkg["request_id"] and kind not in records[rid],"request/variant identity")
        ds,clean,missing,conflicts=census[rid]
        links=pkg["links"];records[rid][kind]=pkg
        if kind=="canonical":require(links==clean and pkg["snapshot"]==req["snapshot"],"canonical inventory")
        member=bool(links) and all(db.execute("SELECT EXISTS(SELECT 1 FROM f WHERE cik=? AND value=?)",(req["cik"],x["fact"]["value"])).fetchone()[0] for x in links)
        linkpass=bool(links) and pkg["snapshot"]==req["snapshot"]
        for x in links:
            if x["role"] not in ds or x["fact"] not in [raw_fact(r) for r in ds[x["role"]]]:
                linkpass=False
        # Independently defined semantic oracle: exact six role bindings plus a unique current value for each role.
        required=not missing and not conflicts
        valid=required and linkpass and len(links)==len(ROLES) and set(x["role"] for x in links)==set(ROLES)
        if kind!="canonical":require(not valid,"mutated package was actually valid")
        d={"membership":bool(member),"link":bool(linkpass),"complete":bool(valid)}
        require(d==e["decisions"],"policy/independent census disagreement")
        for name,pred in d.items():
            outcome=("tp" if valid else "fp") if pred else ("fn" if valid else "tn")
            scores[name][outcome]+=1;breakdown[kind][name+"_"+outcome]+=1
    # Independent inventory of which mutation kinds should exist, including source-available variants.
    for rid,(ds,clean,missing,conflicts) in census.items():
        req=all_req[rid];kinds={"canonical"}
        if clean:
            kinds|={"omit","duplicate","wrong_value","stale_snapshot","wrong_ordinal"}
            if any(x["role"] in INSTANT for x in clean):kinds.add("unknown_instant_start")
            if any(x["role"] in DURATION for x in clean):kinds.add("na_duration_start")
            marks=",".join("?"*len(ROLES))
            for x in clean:
                r=x["fact"];role=x["role"]
                if db.execute(f"SELECT 1 FROM f WHERE cik=? AND accn=? AND end=? AND tag IN ({marks}) AND tag!=? AND unit=? AND value=? LIMIT 1",(req["cik"],req["accn"],req["end"],*ROLES,role,r["unit"],r["value"])).fetchone():kinds.add("same_value_wrong_tag")
                if db.execute(f"SELECT 1 FROM f WHERE cik=? AND accn=? AND end=? AND tag IN ({marks}) AND tag!=? AND unit!=? LIMIT 1",(req["cik"],req["accn"],req["end"],*ROLES,role,r["unit"])).fetchone():kinds.add("different_tag_unit")
                if db.execute("SELECT 1 FROM f WHERE cik=? AND tag=? AND unit=? AND accn=? AND end!=? LIMIT 1",(req["cik"],role,r["unit"],req["accn"],req["end"])).fetchone():kinds.add("wrong_period")
                if db.execute("SELECT 1 FROM f WHERE cik=? AND tag=? AND unit=? AND accn!=? AND end=? AND start IS ? AND value=? LIMIT 1",(req["cik"],role,r["unit"],req["accn"],r["end"],r["start"],r["value"])).fetchone():kinds.add("same_value_wrong_accession")
            # Verify same-numeric scope attacks actually retain numeric value and swap the intended qualifier.
            for kind in ("same_value_wrong_tag","same_value_wrong_accession"):
                if kind in records[rid]:
                    l=records[rid][kind]["links"]
                    pairs=[(a,b) for a,b in zip(clean,l) if a!=b]
                    require(len(l)==len(clean) and len(pairs)==1,"same-number mutation cardinality")
                    a,b=pairs[0];require(a["role"]==b["role"] and a["fact"]["value"]==b["fact"]["value"],"same-number attack")
                    attr="tag" if kind.endswith("tag") else "accn"
                    require(a["fact"][attr]!=b["fact"][attr],"wrong scope mutation")
        require(set(records[rid])==kinds,"variant census mismatch")
    return {"anchors":len(all_req),"source_counts":dict(source_counts),"policy_counts":{k:dict(v) for k,v in scores.items()},
            "per_variant":{k:dict(v) for k,v in breakdown.items()},"checked_proposals":sum(len(v) for v in records.values())}
def main():
    p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("receipt",type=Path);a=p.parse_args()
    db=make_db(a.data);bundle=json.loads(a.receipt.read_text())
    result=validate(db,bundle);controls=[]
    canonical_good=next((i for i,e in enumerate(bundle["receipts"]) if e["proposal"]["variant"]=="canonical" and e["decisions"]["complete"]),None)
    for mode in range(6):
        b=copy.deepcopy(bundle)
        if mode==0:b["receipts"][0]["decisions"]["complete"]=not b["receipts"][0]["decisions"]["complete"]
        if mode==1:b["receipts"].pop()
        if mode==2:b["receipts"].append(b["receipts"][0])
        if mode==3:b["census"].pop()
        if mode==4:b["census"][0]["missing"].append("NotARequiredRole")
        if mode==5:
            idx=canonical_good if canonical_good is not None else 0
            b["receipts"][idx]["proposal"]["snapshot"]="bad"
        try:validate(db,b)
        except (ValueError,KeyError,IndexError):controls.append(mode)
    require(len(controls)==6,"corruption accepted")
    result["controls_rejected"]=len(controls);result["source_rows"]=db.execute("SELECT COUNT(*) FROM f").fetchone()[0]
    result["receipt_sha256"]=hashlib.sha256(a.receipt.read_bytes()).hexdigest()
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=="__main__":main()
