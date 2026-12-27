"""Independent source reconstruction and certificate cost audit."""
import argparse,copy,datetime as dt,hashlib,json
from pathlib import Path
from tools.x369_eligibility import State,produce,revalidate,js

def h(x):return hashlib.sha256(x.encode() if isinstance(x,str) else x).hexdigest()
POLICY="8098be7db3f47de943fad39d1e057ede6cc6cd04"
def states(path,mix):
    raw=(path/"db.json").read_bytes();assert h(raw)=="1af9fea6e03ca7ca15a22bb3fcaf3e351393e3fc9070b6777947da8996f7531b"
    d=json.loads(raw);lookup={(n,day):f["status"] for n,flight in d["flights"].items() for day,f in flight["dates"].items()}
    for rid,r in sorted(d["reservations"].items()):
        s=[r["cabin"].replace("_"," "),r["created_at"],r["insurance"],r["total_baggages"],tuple(lookup[f["flight_number"],f["date"]] for f in r["flights"]),
           ("plan","airline","health","weather","other")[bytes.fromhex(h("x369:reason:"+rid))[0]%5]]
        j=int(h("x369:segment:"+rid),16)%len(s[4])
        yield h(rid),tuple(s)
        if mix=="A":
            changes=[(3,s[3]+1),(5,"health"),(3,s[3]+2),(4,"delayed"),(1,"2024-05-15T13:00:00"),(4,"flying"),(0,"business"),(4,"cancelled")]
        else:
            changes=[(4,"flying"),(4,"landed"),(4,"on time"),(4,"cancelled"),(0,"basic economy"),(1,"2024-05-13T15:00:00"),(2,"no"),(5,"other")]
        for i,v in changes:
            if i==4:
                new=list(s[4]);new[j]=v;s[i]=tuple(new)
            else:s[i]=v
            yield h(rid),tuple(s)

def facts(s):
    cabin,created,insurance,_,statuses,reason=s
    seconds=(dt.datetime(2024,5,15,15)-dt.datetime.fromisoformat(created)).total_seconds()
    v={"recent":0<=seconds<=86400,"business":cabin=="business","insured":insurance=="yes","covered":reason=="weather" or reason=="health"}
    for i,st in enumerate(statuses):
        v[f"flown:{i}"]=st=="flying" or st=="landed";v[f"cancelled:{i}"]=st=="cancelled"
    return v

def oracle(s):
    cabin,created,insurance,_,statuses,reason=s
    age=(dt.datetime(2024,5,15,15)-dt.datetime.fromisoformat(created)).total_seconds()
    if "flying" in statuses or "landed" in statuses:return "TRANSFER"
    if 0<=age<=24*3600 or "cancelled" in statuses or cabin=="business" or (insurance=="yes" and reason in {"health","weather"}):
        return "ELIGIBLE"
    return "INELIGIBLE"

def expected(scope,s,v):
    n=len(s[4]);decision=oracle(s);f=[f"flown:{i}" for i in range(n)]
    options=["recent",*[f"cancelled:{i}" for i in range(n)],"business"]
    if decision=="TRANSFER":w=[next(k for k in f if v[k])]
    elif decision=="ELIGIBLE":
        candidates=[k for k in options if v[k]]
        w=f+([candidates[0]] if candidates else ["insured","covered"])
    else:w=f+options+["insured" if not v["insured"] else "covered"]
    return {"scope":scope,"policy":POLICY,"n":n,"decision":decision,"obligations":[[k,v[k]] for k in w]}

def corruptions():
    n=State("economy",dt.datetime(2024,5,13,15),True,0,("on time","available"),"weather")
    cert,_=produce("scope",n);assert revalidate(cert,"scope",n)[0]
    variants=[]
    for alter in ("omit_flown","flip","wrong_scope","wrong_policy","bad_index","omit_conjunction","duplicate","unknown"):
        c=copy.deepcopy(cert)
        if alter=="omit_flown":c["obligations"].pop(0)
        elif alter=="flip":c["obligations"][0][1]=True
        elif alter=="wrong_scope":c["scope"]="other"
        elif alter=="wrong_policy":c["policy"]="other"
        elif alter=="bad_index":c["obligations"][0][0]="flown:999"
        elif alter=="omit_conjunction":c["obligations"].pop()
        elif alter=="duplicate":c["obligations"].append(c["obligations"][0])
        elif alter=="unknown":c["obligations"].append(["unknown",True])
        assert not revalidate(c,"scope",n)[0];variants.append(alter)
    return variants

def audit(source,out):
    r=json.loads((out/"report.json").read_text());files={};total=0
    for m in ("A","B"):
        for arm in ("full","blind","snapshot","certificate"):
            p=out/f"{m}-{arm}.jsonl";data=p.read_bytes();files[p.name]=h(data)
            counts={k:0 for k in r["arms"][m][arm]};previous_scope=None;cert=None;last=None
            stream=iter(states(source,m))
            for line in data.splitlines():
                row=json.loads(line);assert len(row["steps"])==9
                assert row["scope"]!=previous_scope
                previous_scope=row["scope"]
                for i,receipt in enumerate(row["steps"]):
                    scope,s=next(stream);assert scope==row["scope"]
                    v=facts(s);truth=oracle(s);fields=checks=0;rebuild=True
                    if i and arm=="blind":rebuild=False
                    elif i and arm=="snapshot":
                        # Candidate compares typed datetime/insurance, not source text.
                        # Across this source, timestamp text has one precision format.
                        for before,after in zip(last,s):
                            fields+=1
                            if before!=after:break
                        rebuild=last!=s
                    elif i and arm=="certificate":
                        rebuild=False
                        for key,value in cert["obligations"]:
                            checks+=1
                            if v[key]!=value:rebuild=True;break
                    if rebuild:cert=expected(scope,s,v);checks+=len(v)
                    d=cert["decision"];last=s
                    check=dict(decision=d,checks=checks,fields=fields,rebuild=rebuild,witness=len(cert["obligations"]),
                               certificate_sha256=h(js(cert)),certificate_bytes=len(js(cert).encode()))
                    assert receipt==check
                    counts["correct"]+=truth==d;counts["total"]+=1
                    counts["stale_eligible"]+=truth!="ELIGIBLE" and d=="ELIGIBLE"
                    counts["stale_transfer"]+=truth!="TRANSFER" and d=="TRANSFER"
                    counts["missed_eligible"]+=truth=="ELIGIBLE" and d!="ELIGIBLE"
                    counts["missed_transfer"]+=truth=="TRANSFER" and d!="TRANSFER"
                    for k in ("checks","fields","rebuild","witness","certificate_bytes"):counts[k]+=check[k]
                    total+=1
            assert next(stream,None) is None and counts==r["arms"][m][arm]
    audit=dict(verified_receipts=total,receipt_files_sha256=files,corruptions_rejected=corruptions())
    (out/"audit.json").write_text(js(audit));return audit
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();print(js(audit(a.source,a.output)))
