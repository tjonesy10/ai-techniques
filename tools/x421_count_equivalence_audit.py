"""Independent SQL outcome audit, using explicit separately ordered grammar."""
import itertools
import sqlite3
import json
import time
import sys
from collections import Counter
from pathlib import Path

def audit(records):
    counts=Counter()
    seen=set()
    for nulls in itertools.product((False,True), repeat=2):
        # SQLite is the independent row-contribution oracle; no import of generator.
        d=sqlite3.connect(":memory:")
        d.execute("CREATE TABLE t(a INT"+(" NOT NULL" if nulls[0] else "")+", b INT"+(" NOT NULL" if nulls[1] else "")+")")
        expressions=["COUNT("+col+")"+suffix for col in ("*","a","b") for suffix in (""," WHERE a=0"," WHERE a=1"," WHERE b=0"," WHERE b=1")]
        def values(row):
            d.execute("DELETE FROM t")
            if row is not None:
                d.execute("INSERT INTO t VALUES (?,?)",row)
            return [d.execute("SELECT "+s.replace(" WHERE "," FROM t WHERE ") if " WHERE " in s else "SELECT "+s+" FROM t").fetchone()[0] for s in expressions]
        signatures={}
        for row in [None]+list(itertools.product(*[(0,1) if flag else (None,0,1) for flag in nulls])):
            signatures[row]=values(row)
        rr=[x for x in records if tuple(x["flags"])==nulls]
        for x in rr:
            i,j,arm=x["i"],x["j"],x["arm"]
            key=(nulls,i,j,arm)
            if key in seen or not (0<=i<15 and 0<=j<15) or arm not in ("current","stale","false"):
                raise ValueError("identity")
            seen.add(key)
            base=signatures[(0,0)][i]==signatures[(0,0)][j]
            eq=all(v[i]==v[j] for v in signatures.values())
            if base!=x["base"]: raise ValueError("base")
            if arm!="current":
                if x["verdict"]!="unknown" or x["witness"] is not None: raise ValueError("scope")
                counts["unbound_unknown"]+=1
                continue
            if x["verdict"]=="proven":
                if not eq or x["witness"] is not None: raise ValueError("proof")
                counts["proven"]+=1
                counts["nonidentical_proven"]+=i!=j
            elif x["verdict"]=="disproven":
                witness=tuple(x["witness"])
                if eq or witness not in signatures or signatures[witness][i]==signatures[witness][j]: raise ValueError("witness")
                counts["disproven"]+=1
                counts["coincidental_disproven"]+=base
            else:
                counts["current_unknown"]+=1
            counts["base_matches"]+=base
            counts["true_equivalents"]+=eq
            if i==j and x["verdict"]!="proven": raise ValueError("identical")
        d.close()
    if len(seen)!=2700 or len(records)!=2700: raise ValueError("coverage")
    return dict(counts)
def main(path):
    w,c=time.perf_counter(),time.process_time()
    records=[json.loads(s) for s in Path(path).read_text().splitlines()]
    counts=audit(records)
    indices=[next(i for i,r in enumerate(records) if r["verdict"]==v) for v in ("proven","disproven","unknown")]
    rejected=0
    for idx,change in zip(indices,({"base":not records[indices[0]]["base"]},{"witness":[0,0] if records[indices[1]]["base"] else None},{"verdict":"proven"})):
        mutation=records.copy()
        mutation[idx]={**mutation[idx],**change}
        try: audit(mutation)
        except (ValueError,TypeError): rejected+=1
    gates=[len(records)==2700,counts["unbound_unknown"]==1800,counts["proven"]==counts["true_equivalents"],counts["nonidentical_proven"]>0,counts["coincidental_disproven"]>0,counts.get("current_unknown",0)==0,rejected==3]
    print(json.dumps(dict(counts=counts,controls_rejected=rejected,gates=gates,cpu_s=time.process_time()-c,wall_s=time.perf_counter()-w)))
    if not all(gates): sys.exit(1)
if __name__=="__main__":
    main(sys.argv[1])
