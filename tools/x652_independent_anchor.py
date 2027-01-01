"""Historical source pin versus self-pinning, with local atomic publication."""
import hashlib, json, sqlite3, sys, time
from pathlib import Path
PINS = {
 "3.27.0": ("d46e94e2c78ceede1cfc63cfa0396472d2798d4c","8970ea00c761a7bd7c9f63a6a9572b2d09b8d930",318777,"157789ba91984aecba5c67b84168dbbd41a235b910a7569aa64bf42a88b24290",699),
 "3.28.0": ("c4a7237ec8f4654e867546f9f409749300f1bf4c","4b7c3d5537191f08dc9771cb0ec5f59fe9c3f9ff",332451,"f728c534d8bd1044fc515a2ddb2292be99559021d830bfa3281be0bcd36302ee",727),
 "3.29.0": ("31ba1a50e5397e00a304dbadc76531740e89ee48","79ca1b1f6792d599d4fc680782e1f81f5923b636",339359,"47d1cc681abe31166b342b6cc4aab13a6ba8ea5c48794697fe3bf8b1dbaf509a",740)
}
CASES=("intact","pre-selected","pre-unrelated","pre-reformat","post-source","post-grant","projection")
def sha(raw): return hashlib.sha256(raw).hexdigest()
def canon(obj): return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def strict_pairs(pairs):
    obj={}
    for k,v in pairs:
        if k in obj: raise ValueError("duplicate field")
        obj[k]=v
    return obj
def rows(raw,version):
    doc=json.loads(raw,object_pairs_hook=strict_pairs)
    if doc["licenseListVersion"]!=version: raise ValueError("version")
    result={}
    for r in doc["licenses"]:
        id=r["licenseId"]
        if id in result or not isinstance(r["name"],str) or type(r["isDeprecatedLicenseId"]) is not bool: raise ValueError("row")
        result[id]=[r["name"],r["isDeprecatedLicenseId"]]
    return result
def change(raw,identifier):
    doc=json.loads(raw)
    for r in doc["licenses"]:
        if r["licenseId"]==identifier: r["name"]+=" [altered]"
    return canon(doc)
def independent(db,raw,q):
    res=db.execute("""SELECT json_extract(value,'$.name'),json_extract(value,'$.isDeprecatedLicenseId')
       FROM json_each(?,'$.licenses') WHERE json_extract(value,'$.licenseId')=?""",(raw.decode(),q)).fetchall()
    assert len(res)==1
    return [res[0][0],bool(res[0][1])]
def publish(db,pin,version,query,proposal):
    db.execute("BEGIN IMMEDIATE")
    raw,grant=db.execute("SELECT raw,grant FROM state").fetchone()
    if sha(raw)!=pin or grant!=1 or rows(raw,version)[query]!=proposal:
        db.rollback();return "hold",None
    certificate=canon([version,pin,query,proposal,grant])
    old=db.execute("SELECT receipt FROM publications WHERE request=1").fetchone()
    if old:
        db.commit()
        return ("replay",sha(certificate)) if old[0]==certificate else ("hold",None)
    db.execute("INSERT INTO publications VALUES (1,?)",(certificate,))
    db.commit()
    return "first",sha(certificate)
def case(raw,version,query,kind,anchored):
    db=sqlite3.connect(":memory:",isolation_level=None)
    db.executescript("CREATE TABLE state(raw BLOB,grant INTEGER);CREATE TABLE publications(request INTEGER PRIMARY KEY,receipt BLOB);")
    original=rows(raw,version)[query]
    assert independent(db,raw,query)==original
    other=next(k for k in sorted(rows(raw,version)) if k!=query)
    admitted={"pre-selected":lambda:change(raw,query),"pre-unrelated":lambda:change(raw,other),"pre-reformat":lambda:canon(json.loads(raw))}.get(kind,lambda:raw)()
    pin=PINS[version][3] if anchored else sha(admitted)
    proposed=rows(admitted,version)[query]
    if sha(admitted)!=pin:
        result=("admission-hold",None)
        assert not db.execute("SELECT count(*) FROM publications").fetchone()[0]
    else:
        db.execute("INSERT INTO state VALUES (?,1)",(admitted,))
        if kind=="post-source": db.execute("UPDATE state SET raw=?",(change(raw,other),))
        if kind=="post-grant": db.execute("UPDATE state SET grant=0")
        if kind=="projection": proposed=[proposed[0]+" [wrong]",proposed[1]]
        result=publish(db,pin,version,query,proposed)
        count=db.execute("SELECT count(*) FROM publications").fetchone()[0]
        if result[0]=="first":
            assert count==1 and publish(db,pin,version,query,proposed)==("replay",result[1])
            assert db.execute("SELECT count(*) FROM publications").fetchone()[0]==1
            assert independent(db,admitted,query)==proposed
        else: assert count==0
    db.close()
    return [version,query,kind,anchored,result[0],result[1],proposed==original]
def run(root,reverse):
    start=time.perf_counter();cpu=time.process_time();records=[];sources=[]
    for version,(commit,blob,size,digest,n) in PINS.items():
        raw=(root/(version+".json")).read_bytes()
        assert len(raw)==size and sha(raw)==digest
        assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==blob
        catalog=rows(raw,version); assert len(catalog)==n
        sources.append([version,commit,blob,digest,size,n])
        queries=sorted(catalog)[:8]
        for query in (reversed(queries) if reverse else queries):
            for kind in (reversed(CASES) if reverse else CASES):
                for anchored in (False,True):
                    records.append(case(raw,version,query,kind,anchored))
    groups={}
    for _,_,kind,anchor,status,receipt,equal in records:
        key=f"{'anchor' if anchor else 'self'}:{kind}:{status}"
        groups[key]=groups.get(key,0)+1
    assert len(records)==336
    for arm in ("anchor","self"):
        for kind in CASES:
            status="first" if kind=="intact" or (arm=="self" and kind.startswith("pre-")) else "admission-hold" if kind.startswith("pre-") else "hold"
            assert groups[f"{arm}:{kind}:{status}"]==24
    assert sum(r[6] for r in records if not r[3] and r[2] in ("pre-unrelated","pre-reformat") and r[4]=="first")==48
    assert time.perf_counter()-start<=120
    return dict(gates=[True]*5,counts=groups,sources=sources,canonical_sha256=sha(canon(sorted(records))),cases=len(records),wall_s=time.perf_counter()-start,cpu_s=time.process_time()-cpu)
if __name__=="__main__":
    root=Path(sys.argv[1]); a=run(root,False);b=run(root,True)
    assert a["canonical_sha256"]==b["canonical_sha256"]
    a["gates"].append(True);b["gates"].append(True)
    Path(sys.argv[2]).write_text(json.dumps({"forward":a,"reverse":b},indent=2)+"\n")
