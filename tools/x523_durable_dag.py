"""Synthetic exact reference and genuine process-exit audit."""
import collections
import copy
import json
import resource
import sqlite3
import subprocess
import sys
import tempfile
import time
from decimal import Decimal, localcontext
from pathlib import Path

from runtime import durable_dag as d, schema_reports as base
from runtime.persistent_worker import hash_of, canon

U=[1,0,0,0]; E=[0,1,0,0]; K=[0,0,1,0]; I=[0,0,0,1]
UI=[1,0,0,-1]; KI=[0,0,1,-1]; Z=[0,0,0,0]


def fixture(n, version):
    x=Decimal(n+10)/4
    if version==2 and n%2:
        x+=2
    y=Decimal(n+3)/8
    count=Decimal(n%4+1)
    q=lambda v,u:[*v.as_integer_ratio(),u]
    cells={"a":q(x,U),"b":q(y,U),"c":q(count,I),"price":q(x,UI),
           "mass":q(y,KI),"foreign":q(x,E),"equal":q(x,U)}
    a,b,c,p,m=(["cell",s] for s in ("a","b","c","price","mass"))
    r=["ref",0]
    with localcontext() as ctx:
        ctx.prec=80
        if n%4==0:
            program=[["subtract",a,b],["divide",r,c]]
            expected=[(x-y,U),((x-y)/count,UI)]
        elif n%4==1:
            program=[["multiply",p,c],["add",r,b]]
            expected=[(x*count,U),(x*count+y,U)]
        elif n%4==2:
            program=[["multiply",m,c]]
            expected=[(y*count,K)]
        else:
            program=[["divide",a,b]]
            expected=[(x/y,Z)]
    return cells,program,expected


def reference(values,expected):
    with localcontext() as ctx:
        ctx.prec=80
        return len(values)==len(expected) and all(
            u==unit and abs(Decimal(a)/Decimal(b)-v)<=Decimal("1e-70")*max(1,abs(v))
            for (a,b,u),(v,unit) in zip(values,expected))


def rehash(r, **changes):
    body={k:v for k,v in r.items() if k!="digest"}
    body.update(changes)
    return dict(body,digest=hash_of(body))


def count_rows(path):
    with sqlite3.connect(path) as c:
        return c.execute("SELECT COUNT(*) FROM dag_reports").fetchone()[0]


def child(path,task,r,crash):
    p=subprocess.run([sys.executable,"-m","tools.x523_durable_dag","child",str(path),task,canon(r),crash],
                     capture_output=True,text=True,timeout=15)
    assert p.returncode==(77 if crash=="before" else 93), (p.returncode,p.stderr,p.stdout)


def run(reverse):
    counts=collections.Counter(); trace=[]
    t=time.process_time(); w=time.perf_counter(); children=resource.getrusage(resource.RUSAGE_CHILDREN)
    with tempfile.TemporaryDirectory() as root:
        for n in sorted(range(24),reverse=reverse):
            path=Path(root)/f"{n}.db"; task=f"case-{n}"
            epoch=base.set_grant(path,task,True)
            for version in (1,2):
                cells,p,expected=fixture(n,version)
                source=d.install(path,version,cells)
                b=dict(task=task,rev=version,epoch=epoch,version=version,source=source,program=p,unit=expected[-1][1])
                values=d.evaluate(p,cells)
                assert reference(values,expected)
                r=d.make_receipt(b,values)
                if version==1:
                    invalid=copy.deepcopy(b);invalid["unit"]=E
                    assert d.authorize(path,invalid,d.sign(invalid))=="held"
                    invalid=copy.deepcopy(b);invalid["program"]=[["add",["cell","a"],["cell","foreign"]]]
                    invalid["unit"]=U
                    assert d.authorize(path,invalid,d.sign(invalid))=="held"
                    assert d.authorize(path,b,"0"*64)=="held"
                    assert d.publish(path,task,r)=="held"
                    counts["initial_holds"]+=4
                else:
                    assert not d.read(path,task,previous)
                    assert d.publish(path,task,previous)=="held"
                    counts["source_holds"]+=1
                    counts["unchanged_versions"]+=cells==fixture(n,1)[0]
                assert d.authorize(path,b,d.sign(b))=="accepted"
                assert d.authorize(path,b,d.sign(b))=="reuse"
                modified=copy.deepcopy(p);modified[0][0]="subtract" if p[0][0]!="subtract" else "add"
                v=copy.deepcopy(values);v[0][0]+=v[0][1]
                dim=copy.deepcopy(values);dim[0][2]=E
                for bad in (rehash(r,program=modified),rehash(r,values=v),rehash(r,source="0"*64),
                            rehash(r,task="other"),rehash(r,rev=True if version==1 else 1),rehash(r,values=dim)):
                    assert d.publish(path,task,bad)=="held"
                    counts["mutants_held"]+=1
                    counts["terminal_only_wrong_accepts"]+=bad["values"][-1][:2]==r["values"][-1][:2]
                child(path,task,r,"before" if version==1 else "after")
                counts["actual_exits"]+=1
                assert count_rows(path)==(0 if version==1 else 2)
                assert d.read(path,task,r)==(version==2)
                assert d.publish(path,task,r)==("publish" if version==1 else "reuse")
                assert d.read(path,task,r)
                assert d.publish(path,task,r)=="reuse"
                counts["exact"]+=1;counts["replayed"]+=1
                trace.append([n,version,r["digest"]])
                previous=r
            base.set_grant(path,task,False)
            assert d.publish(path,task,r)=="held" and not d.read(path,task,r)
            base.set_grant(path,task,True)
            assert d.publish(path,task,r)=="held" and not d.read(path,task,r)
            assert d.authorize(path,b,d.sign(b))=="held"
            counts["revocation_holds"]+=1
            assert count_rows(path)==2
            counts["two_rows"]+=1
    end=resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(counts=dict(counts),digest=hash_of(sorted(trace)),cpu_parent=time.process_time()-t,
                cpu_children=end.ru_utime+end.ru_stime-children.ru_utime-children.ru_stime,
                wall=time.perf_counter()-w)


def main(dest):
    out=[run(False),run(True)]
    c=out[0]["counts"]
    gates=[c["exact"]==c["replayed"]==48,c["actual_exits"]==48,
           c["mutants_held"]==288 and c["terminal_only_wrong_accepts"]>=192,
           c["source_holds"]==c["revocation_holds"]==24,
           c["initial_holds"]==96 and c["two_rows"]==24,
           c==out[1]["counts"] and out[0]["digest"]==out[1]["digest"]]
    Path(dest).write_text(json.dumps(dict(gates=gates,replays=out),indent=2)+"\n")
    print(json.dumps(dict(gates=gates,replays=out),indent=2))


if __name__=="__main__":
    if sys.argv[1]=="child":
        _,_,path,task,raw,crash=sys.argv
        d.publish(path,task,json.loads(raw),crash)
        raise SystemExit(1)
    main(sys.argv[1])
