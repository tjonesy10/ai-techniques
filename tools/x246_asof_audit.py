"""Independent SQLite filed-time coherence oracle; no X246 candidate imports."""
import argparse,collections,copy,hashlib,json
from pathlib import Path
from tools.x243_scope_audit import make_db,requests,scope_rows,raw_fact,ROLES,require

POLICIES=("cached_original","latest_per_role","latest_complete_fallback","coherent_latest")
def req_for(base,accn,filed):
    e={k:v for k,v in base.items() if k!="id"};e.update(accn=accn,filed=filed)
    e["id"]=hashlib.sha256(json.dumps(e,sort_keys=True,separators=(",",":")).encode()).hexdigest();return e
def typed(db,req):
    source={role:scope_rows(db,req,role) for role in ROLES}
    stats={k:"missing" if not v else "unique" if len({x["value"] for x in v})==1 else "conflict" for k,v in source.items()}
    return {r:raw_fact(source[r][0]) for r in ROLES if stats[r]=="unique"},stats
def pack(target,links):
    if set(links)!=set(ROLES):return None
    return {"request_id":target["id"],"snapshot":target["snapshot"],"links":[{"role":k,"fact":v} for k,v in sorted(links.items())]}
def horizon_table(db,base):
    d=db.execute("SELECT MIN(date(?,'+370 days'),'2025-12-31')",(base["filed"],)).fetchone()[0]
    return {"initial":base["filed"],"plus370":d,"final":"2025-12-31"}
def oracle(db,base,horizon):
    cutoff=horizon_table(db,base)[horizon]
    rows=db.execute("""SELECT DISTINCT accn,filed FROM f WHERE cik=? AND tag='NetIncomeLoss' AND unit='USD'
                        AND form='10-K' AND start=? AND end=? AND filed>=? AND filed<=? AND accn IS NOT NULL AND accn!='' ORDER BY filed DESC,accn DESC""",
                        (base["cik"],base["start"],base["end"],base["end"],cutoff)).fetchall()
    scopes=[req_for(base,r["accn"],r["filed"]) for r in rows]
    target=scopes[0]
    sets=[typed(db,r) for r in scopes]
    target_links,stats=sets[0];old,_=typed(db,base)
    coherent=pack(target,target_links)
    merged={}
    for links,_ in sets:
        for role,f in links.items():merged.setdefault(role,f)
    fallback=next((x for links,_ in sets if (x:=pack(target,links)) is not None),None)
    packages={"cached_original":pack(target,old),"latest_per_role":pack(target,merged),"latest_complete_fallback":fallback,"coherent_latest":coherent}
    decisions={};same_values={}
    for name,p in packages.items():
        decisions[name]={"released":p is not None,"valid":p is not None and p==coherent}
        if p is not None and coherent is not None:
            same_values[name]=all(x["fact"]["value"]==y["fact"]["value"] for x,y in zip(p["links"],coherent["links"]))
    return {"base":base,"horizon":horizon,"cutoff":cutoff,"target":target,"eligible_accessions":[r["accn"] for r in scopes],"target_scope":stats,
            "proposals":packages,"decisions":decisions,"same_values_as_latest":same_values}
def validate(db,records,do_controls=False):
    bases=requests(db);actual=collections.Counter((r["base"]["id"],r["horizon"]) for r in records)
    expected=collections.Counter((rid,h) for rid in bases for h in ("initial","plus370","final"))
    require(actual==expected,"cutoff request census")
    totals=collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
    stats=collections.defaultdict(collections.Counter)
    for r in records:
        h=r["horizon"];o=oracle(db,bases[r["base"]["id"]],h)
        require(r==o,"candidate targets, provenance, scope or policy mismatch")
        changed=o["target"]["accn"]!=o["base"]["accn"]
        complete=o["proposals"]["coherent_latest"] is not None
        stats[h].update({"queries":1,"changed_target":int(changed),"complete_target":int(complete),"changed_complete":int(changed and complete),
                         "missing_target":int("missing" in o["target_scope"].values()),"conflicting_target":int("conflict" in o["target_scope"].values())})
        for pname,decision in o["decisions"].items():
            c=totals[h][pname]
            if decision["released"]:
                if decision["valid"]:c["valid"]+=1
                else:
                    c["invalid"]+=1
                    if complete and o["same_values_as_latest"].get(pname):c["invalid_same_values"]+=1
                    if complete and not o["same_values_as_latest"].get(pname):c["invalid_different_values"]+=1
                    if len({x["fact"]["accn"] for x in o["proposals"][pname]["links"]})>1:c["mixed_accessions"]+=1
            else:
                c["hold"]+=1
                if complete:c["false_hold"]+=1
    return {"stats":{k:dict(v) for k,v in stats.items()},"policies":{h:{k:dict(v) for k,v in p.items()} for h,p in totals.items()},"cutoff_requests":len(records)}
def main(a):
    db=make_db(a.data);records=json.loads(a.receipts.read_text());r=validate(db,records);controls=0
    for mode in range(6):
        x=copy.deepcopy(records)
        if mode==0:x.pop()
        if mode==1:x.append(x[0])
        if mode==2:x[0]["target"]["accn"]="wrong"
        if mode==3:x[0]["cutoff"]="2026-12-31"
        if mode==4:x[0]["decisions"]["coherent_latest"]["valid"]=not x[0]["decisions"]["coherent_latest"]["valid"]
        if mode==5:x[0]["target_scope"][ROLES[0]]="invalid"
        try:validate(db,x)
        except ValueError:controls+=1
    require(controls==6,"audit corruption control")
    r["controls_rejected"]=controls;r["receipt_sha256"]=hashlib.sha256(a.receipts.read_bytes()).hexdigest()
    print(json.dumps(r,sort_keys=True,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("receipts",type=Path);main(p.parse_args())
