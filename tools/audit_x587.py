"""Independent coefficient and identity recount, reading exact original source rows."""
import argparse,collections,csv,gzip,hashlib,json,time
from pathlib import Path
from fractions import Fraction
from math import prod
FACTORS=("speed","rate","grit","direction","batch")
MASKS=("full","minus:0","minus:31","fraction:1:0","fraction:3:1","fraction:31:0")
def stable(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def sha(x):return hashlib.sha256(stable(x).encode()).hexdigest()
def qref(s):
    if s[0]=="H":return None
    k,rest=s.split(":");parts=rest.split("|")
    axes=[i for i,n in enumerate(FACTORS) if n in parts[0].split(",")]
    fixed=[] if k=="G" else [[i,int(dict(x.split("=") for x in parts[1].split(","))[n])] for i,n in enumerate(FACTORS) if n in dict(x.split("=") for x in parts[1].split(","))]
    return ["global" if k=="G" else "local",axes,fixed]
def infer_support(q,table):
    if q is None:return set()
    return {i for i,(f,v,o) in table.items() if all(f[j]==s for j,s in q[2])}
def value(q,table):
    ids=infer_support(q,table)
    return sum((Fraction(prod(table[i][0][j] for j in q[1])*table[i][1],len(ids)//2) for i in ids),Fraction())
def present(mask,table):
    if mask=="full":return set(table)
    x=mask.split(":")
    if x[0]=="minus":return set(table)-{int(x[1])}
    m,p=map(int,x[1:])
    return {i for i in table if sum(1 for j in range(5) if m&(1<<j) and table[i][0][j]==1)%2==p}
def audit(qpath,source_path,input_path):
    start=time.process_time()
    rows=list(csv.DictReader(qpath.read_text().splitlines(),delimiter="\t"))
    qs={r["id"]:r for r in rows}
    groups=collections.Counter(r["group"] for r in rows)
    refs={rid:qref(r["query"]) for rid,r in qs.items()}
    tab={int(r["address"])-1:([int(r[n]) for n in FACTORS],int(r["strength_cents"]),int(r["run_order"])) for r in csv.DictReader(source_path.read_text().splitlines())}
    equal={i:(f,10000,o) for i,(f,v,o) in tab.items()}
    d={1:hashlib.sha256(source_path.read_bytes()).hexdigest(),2:sha(sorted(equal.items()))}
    tables={1:tab,2:equal}
    data=json.loads(gzip.decompress(input_path.read_bytes()));stats={}
    expected={(r["id"],v,m) for r in rows for v in (1,2) for m in MASKS}
    all_complete=True;all_receipts=True;repeat=True
    for arm,record in data["first"].items():
        rr=record["rows"];second=data["second"][arm]
        repeat &= sha(rr)==sha(second["rows"])
        keys={(r["id"],r["revision"],r["mask"]) for r in rr}
        all_complete &= len(rr)==len(expected) and keys==expected
        c=collections.Counter()
        for r in rr:
            rid,rev,mask=r["id"],r["revision"],r["mask"]
            t=tables[rev];allowed=present(mask,t);q=refs[rid];prop=r["selected"];rec=r["receipt"]
            identified=q is not None and infer_support(q,t)<=allowed
            c["identified"]+=identified
            c["advisory_exact"]+=r["proposed"]==q and q is not None
            c["confirmation_count"]+=r["confirmation"] is not None
            if rec is None:c["holds"]+=1;continue
            s=infer_support(prop,t)
            v=value(prop,t)
            ok=(rec["query"]==prop and rec["value"]==[v.numerator,v.denominator] and rec["digest"]==d[rev] and rec["revision"]==rev and rec["allowed"]==sorted(allowed) and s<=allowed and sorted(rec["cells"])==[[i,t[i][1]] for i in sorted(s)])
            if arm=="confirmed":
                ok &= r["confirmation"]==dict(request=rid,query=prop,digest=d[rev],revision=rev,permission=sha(sorted(allowed)))
            all_receipts &= ok
            if prop==q and identified and ok:c["correct"]+=1
            else:
                c["wrong_intent"]+=prop!=q
                c["unsupported"]+=not identified
                c["wrong_release"]+=1
                if q is not None and prop!=q and v==value(q,t):c["equal_value_wrong_identity"]+=1
        stats[arm]=dict(c,cpu_s=record["cpu_s"],wall_s=record["wall_s"],repeat_cpu_s=second["cpu_s"],repeat_wall_s=second["wall_s"])
    conf=stats["confirmed"]
    gates=[len(rows)==len(qs)==len({r["text"] for r in rows})==60 and set(groups.values())=={12} and len(groups)==5,
           all_complete and all_receipts,
           conf["correct"]==conf["identified"] and not conf.get("wrong_release",0),
           len(data["mutations"])==8 and all(data["mutations"].values()),
           stats["keyword"].get("equal_value_wrong_identity",0)>0 and data["mutations"]["axes"] and data["mutations"]["context"],
           repeat and all(s["cpu_s"]>=0 and s["repeat_cpu_s"]>=0 for s in stats.values())]
    return dict(stats=stats,gates=gates,groups=dict(groups),mutations=data["mutations"],source_sha256=d[1],questions_sha256=hashlib.sha256(qpath.read_bytes()).hexdigest(),audit_cpu_s=time.process_time()-start)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("questions","source","input","out"):p.add_argument("--"+name,required=True,type=Path)
    a=p.parse_args();r=audit(a.questions,a.source,a.input);a.out.write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r,indent=2))
