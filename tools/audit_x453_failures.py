"""Retrospective diagnosis of X453; no new candidate scoring."""
import argparse,csv,hashlib,io,json,zipfile
from collections import Counter
from pathlib import Path
from tools.x453_squall_schema import PAT,WTQ_ROOT,colidx,integer,norm,schema,project,g,verify_inputs

def audit(a,b,receipts):
    verify_inputs(a,b)
    records={r["nt"]:r for r in json.loads(a.read_text())}
    prior=json.loads(receipts.read_text())
    causes=Counter()
    with zipfile.ZipFile(b) as z:
        for rec in prior:
            if rec["supported"]:
                rank=rec["rank"]
                if rank>5:causes["rank_6_10" if rank<=10 else "rank_11_50" if rank<=50 else "rank_gt_50"]+=1
                continue
            r=records[rec["id"]]
            p1,p2=r["tbl"].split("_")
            raw=z.read(f"{WTQ_ROOT}/csv/{p1}-csv/{p2}.csv")
            assert hashlib.sha256(raw).hexdigest()==rec["table_sha"]
            _,*rows=list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
            rows=[[norm(v) for v in row] for row in rows]
            agg,measure,col,suffix,_=PAT.fullmatch(" ".join(x[1] for x in r["sql"])).groups()
            s,_=schema(r["tbl"],rows)
            if not g.schema_ok(s):causes["schema_invalid"]+=1
            elif not g.rows_ok(s,project(s,rows)):causes["source_bound"]+=1
            elif dict(s["columns"])[col]!=("int" if suffix else "text"):
                causes["filter_column_type_mismatch"]+=1
                vals=[row[colidx(col)] for row in rows if row[colidx(col)]]
                if suffix and any(integer(v) is not None for v in vals) and any(integer(v) is None for v in vals):
                    causes["mixed_numeric_and_other_filter_cells"]+=1
            elif agg=="sum" and dict(s["columns"]).get(measure.split("_")[0])!="int":causes["measure_column_type_mismatch"]+=1
            else:causes["other_unsupported"]+=1
    return dict(scope="retrospective_error_analysis_only",receipt_sha256=hashlib.sha256(receipts.read_bytes()).hexdigest(),cases=len(prior),causes=dict(causes))
def main():
    p=argparse.ArgumentParser();p.add_argument("squall",type=Path);p.add_argument("wtq",type=Path);p.add_argument("receipts",type=Path);args=p.parse_args()
    print(json.dumps(audit(args.squall,args.wtq,args.receipts),indent=2,sort_keys=True))
if __name__=="__main__":main()
