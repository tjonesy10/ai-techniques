"""Focused regression of known X453 structural failures, not held-out eval."""
import argparse,csv,hashlib,io,json,tempfile,zipfile
from pathlib import Path
from runtime import schema_reports as g,tabular_views as v
from runtime.persistent_worker import hash_of
from tools.x453_squall_schema import PAT,WTQ_ROOT,colidx,integer,norm,raw_expected,verify_inputs

def check(a,b,receipts):
    verify_inputs(a,b)
    records={r["nt"]:r for r in json.loads(a.read_text())}
    output=[]
    with zipfile.ZipFile(b) as z,tempfile.TemporaryDirectory() as tmp:
        for rec in json.loads(receipts.read_text()):
            if rec["supported"]:continue
            r=records[rec["id"]]
            p1,p2=r["tbl"].split("_")
            raw=z.read(f"{WTQ_ROOT}/csv/{p1}-csv/{p2}.csv")
            assert hashlib.sha256(raw).hexdigest()==rec["table_sha"]
            headers,*rows=list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
            agg,measure,col,suffix,literal=PAT.fullmatch(" ".join(x[1] for x in r["sql"])).groups()
            lit=integer(literal) if suffix else norm(literal[1:-1].replace("''","'"))
            old=dict(filter=col,value=lit,agg=agg,measure=measure.split("_")[0] if agg=="sum" else None)
            assert hash_of(old)==rec["gold"]
            target=raw_expected([[norm(c) for c in row] for row in rows],colidx(col),lit,bool(suffix),agg,colidx(measure) if agg=="sum" else None)
            assert target==rec["target"]
            cols=[[f"c{i+1}",h] for i,h in enumerate(headers)]
            p=dict(filter=v.view_id(col,"int" if suffix else "text"),value=lit,agg=agg,measure=v.view_id(old["measure"],"int") if agg=="sum" else None)
            s,projected=v.expand(r["tbl"],cols,rows)
            assert all([row[i*3] for i in range(len(headers))]==rawrow for row,rawrow in zip(projected,rows))
            assert p in g.catalog(s,projected)
            db=Path(tmp)/(r["nt"]+".db")
            v.install(db,1,r["tbl"],cols,rows)
            alt=next(x for x in g.catalog(s,projected) if x!=p)
            offer=g.open_offer(db,r["nt"],1," ".join(r["nl"]),[alt])
            assert offer["status"]=="opened"
            epoch=g.set_grant(db,r["nt"],True)
            body=dict(task=r["nt"],rev=1,offer=offer["digest"],epoch=epoch,mode="correct",plan=p)
            assert g.generate(db,r["nt"])=={"status":"held"}
            assert g.approve(db,body,"invalid")=={"status":"held"}
            assert g.approve(db,body,g.sign(body))=={"status":"accepted"}
            first=g.generate(db,r["nt"])
            assert first["status"]=="publish" and first["report"]["value"]==target
            # Raw-only change: normalized and int views stay identical.
            revised=[row[:] for row in rows];revised[0][0]=" "+revised[0][0]
            v.install(db,2,r["tbl"],cols,revised)
            assert not g.read(db,r["nt"],first["report"])
            second=g.generate(db,r["nt"])
            assert second["status"]=="publish" and second["report"]["value"]==target and g.read(db,r["nt"],second["report"])
            assert first["report"]["source"]!=second["report"]["source"]
            assert g.generate(db,r["nt"])==dict(status="reuse",report=second["report"])
            output.append(dict(id=rec["id"],table_sha=rec["table_sha"],target=target,plan=hash_of(p),first=first["report"]["receipt"],second=second["report"]["receipt"],raw_revision_held=True))
    assert len(output)==12
    return dict(scope="retrospective_focused_regression_not_heldout",prior_receipt_sha256=hashlib.sha256(receipts.read_bytes()).hexdigest(),cases=len(output),exact_reports=2*len(output),trace_digest=hash_of(output),receipts=output)

def main():
    p=argparse.ArgumentParser();p.add_argument("squall",type=Path);p.add_argument("wtq",type=Path);p.add_argument("receipts",type=Path);args=p.parse_args()
    first=check(args.squall,args.wtq,args.receipts)
    assert first==check(args.squall,args.wtq,args.receipts)
    print(json.dumps(dict(first,repeat=True),indent=2,sort_keys=True))
if __name__=="__main__":main()
