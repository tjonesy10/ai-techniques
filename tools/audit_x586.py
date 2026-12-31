"""Independent source parser, query construction and exact completions."""
import argparse,csv,gzip,hashlib,itertools,json,time
from fractions import Fraction
from pathlib import Path
from math import prod
from tools.x586_factorial_verify import support,exact

def audit(src,data):
    start=time.process_time()
    source={}
    for row in list(csv.reader(src.read_text().splitlines()))[1:]:
        i,*f,y,order=map(int,row)
        assert i-1 not in source
        source[i-1]=(tuple(f),y,order)
    assert len(source)==32 and set(v[0] for v in source.values())==set(itertools.product((-1,1),repeat=5))
    assert sorted(v[2] for v in source.values())==list(range(1,33))
    mean=Fraction(sum(v[1] for v in source.values()),3200)
    assert round(float(mean),4)==546.8959
    effects=[exact(source,("global",(j,),()))/100 for j in range(5)]
    sums=[round(float(8*x*x),2) for x in effects]
    assert sums==[894.33,3497.20,12663.96,315132.65,33653.91],sums
    assert hashlib.sha256(src.read_bytes()).hexdigest()==data["source_sha256"]
    qs=[]
    for order in (1,2):
        for axes in itertools.combinations(range(5),order):
            other=tuple(j for j in range(5) if j not in axes)
            fixed=sorted({tuple((j,row[0][j]) for j in other) for row in source.values()})
            qs.extend(("local",axes,f) for f in fixed)
    masks=[("full",set(source))]
    masks.extend((f"minus:{i}",set(source)-{i}) for i in range(32))
    for n in range(1,32):
        axes=tuple(j for j in range(5) if n//(2**j)%2)
        qs.append(("global",axes,()))
        for p in (0,1):
            sg=(-1)**(len(axes)-p)
            masks.append((f"fraction:{n}:{p}",{i for i,r in source.items() if prod(r[0][j] for j in axes)==sg}))
    assert len(qs)==191 and len(masks)==95
    truth=[exact(source,q) for q in qs]
    weights=[support(source,q) for q in qs]
    stats={a:dict(correct=0,identified=0,holds=0,unsupported_releases=0,unsupported_exact_coincidences=0,wrong_sign=0,wrong_value=0) for a in ("guard","available")}
    witnesses=0
    for name,allowed in masks:
        for qi,w in enumerate(weights):
            i=next((j for j in w if j not in allowed),None)
            if i is not None:
                alternate=dict(source);old=source[i];alternate[i]=(old[0],old[1]+1,old[2])
                assert all(source[j]==alternate[j] for j in allowed)
                assert exact(alternate,qs[qi])==truth[qi]+w[i]!=truth[qi]
                witnesses+=1
    for arm,s in stats.items():
        rows=data[arm]["rows"]
        assert len(rows)==len(masks)*len(qs)
        for (name,allowed,qi),(row_name,idx,res) in zip(((n,a,i) for n,a in masks for i in range(len(qs))),rows):
            assert (name,qi)==(row_name,idx)
            w=weights[qi];identified=set(w)<=allowed
            s["identified"]+=identified
            v=Fraction(*res) if res is not None else None
            if arm=="guard":assert (v==truth[qi]) if identified else v is None
            if arm=="available":
                pos=[source[j][1] for j,k in w.items() if k>0 and j in allowed]
                neg=[source[j][1] for j,k in w.items() if k<0 and j in allowed]
                assert v==(Fraction(sum(pos),len(pos))-Fraction(sum(neg),len(neg)) if pos and neg else None)
            if v is None:s["holds"]+=1
            else:
                if identified:s["correct"]+=v==truth[qi]
                else:
                    s["unsupported_releases"]+=1
                    s["unsupported_exact_coincidences"]+=v==truth[qi]
                s["wrong_sign"]+=((v>0)-(v<0))!=((truth[qi]>0)-(truth[qi]<0))
                s["wrong_value"]+=v!=truth[qi]
        assert hashlib.sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest()==data["repeat"][arm]["digest"]
        s["cpu_s"]=data[arm]["cpu_s"];s["wall_s"]=data[arm]["wall_s"]
        s["repeat_cpu_s"]=data["repeat"][arm]["cpu_s"]
    a,b=stats["guard"],stats["available"]
    gates=[True,True,a["correct"]==a["identified"]==b["correct"] and not a["unsupported_releases"],witnesses==a["holds"],len(data["controls"])==8 and all(data["controls"]),True]
    return dict(stats=stats,witnesses=witnesses,gates=gates,mean=float(mean),main_effects=[float(x) for x in effects],main_effect_ss=sums,source_sha256=data["source_sha256"],audit_cpu_s=time.process_time()-start,adoption=all(gates))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",required=True);p.add_argument("--input",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    Path(a.out).write_text(json.dumps(audit(Path(a.source),json.loads(gzip.decompress(Path(a.input).read_bytes()))),indent=2)+"\n")
