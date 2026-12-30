"""Source-assisted persistent turn execution; raw source text never published."""
import collections
import copy
import datetime
import hashlib
import json
import re
import resource
import subprocess
import sys
import tempfile
import time
import zipfile
from decimal import Decimal, localcontext, InvalidOperation
from fractions import Fraction
from pathlib import Path

from runtime import calculation_dag as g, durable_dag as d, schema_reports as base
from runtime.persistent_worker import canon, hash_of
from tools.x523_durable_dag import rehash, count_rows

PIN = "d764271fae60d81b62e6d58dfc481807ebc8cfbcd633811241723c4a2101072a"
STEP = re.compile(r"(add|subtract|multiply|divide)\(([^,()]+),\s*([^,()]+)\)")


def qualify(row):
    cells = {}
    for i, line in enumerate(row["table"][1:], 1):
        for j, s in enumerate(line[1:], 1):
            try:
                v, _ = g.surface(s)
                if abs(v) <= 10**9:
                    cells[f"{i}:{j}"] = d.quantity(v, d.ZERO)
            except g.Hold:
                pass
    if not d.cells_ok(cells):
        raise g.Hold("cells")

    def operand(s):
        s = s.strip()
        if re.fullmatch(r"#\d+", s):
            return ["ref", int(s[1:])]
        if re.fullmatch(r"const_\d+", s):
            return ["const", int(s[6:])]
        if not g.NUM.fullmatch(s):
            raise g.Hold("operand")
        val = Fraction(s)
        found = [k for k, v in cells.items() if Fraction(*v[:2]) == val]
        if len(found) != 1:
            raise g.Hold("ambiguous_or_missing_cell")
        return ["cell", found[0]]

    programs = []
    for raw in row["annotation"]["turn_program"]:
        raw = raw.strip()
        if g.NUM.fullmatch(raw):
            programs.append(operand(raw)[1])  # literal cell observation
            continue
        chunks = re.split(r"\),\s*", raw)
        chunks = [s+")" for s in chunks[:-1]] + chunks[-1:]
        program = []
        for chunk in chunks:
            m = STEP.fullmatch(chunk)
            if not m:
                raise g.Hold("syntax_or_op")
            program.append([m[1], operand(m[2]), operand(m[3])])
        d.evaluate(program, cells)  # bounded executable grammar only; no publisher scores
        programs.append(program)
    if not any(prefix(a,b) for a,b in zip(programs,programs[1:])):
        raise g.Hold("no_adjacent_prefix")
    return cells, programs


def prefix(a,b):
    return type(a) is list and type(b) is list and len(a)<len(b) and b[:len(a)]==a


def screen(rows):
    counts=collections.Counter()
    admitted=[]
    reports=set()
    for row in sorted(rows,key=lambda r:hash_of(r["id"])):
        try:
            cells,programs=qualify(row)
        except g.Hold as ex:
            counts[str(ex)]+=1
            continue
        if row["filename"] in reports:
            counts["duplicate_report"]+=1
            continue
        reports.add(row["filename"])
        if len(admitted)>=48:
            counts["over_cap"]+=1
            continue
        counts["selected"]+=1
        admitted.append((row,cells,programs))
    return admitted,dict(counts)


def raw_cell(row,key):
    i,j=map(int,key.split(":"))
    s=row["table"][i][j]
    s="".join(ch for ch in s if ch not in "$, \t")
    if s.startswith("(") and s.endswith(")"):
        s="-"+s[1:-1]
    return Decimal(s)


def independently(row,raw,program):
    """Parse raw annotation separately; verify source address before arithmetic."""
    with localcontext() as ctx:
        ctx.prec=80
        if type(program) is str:
            v=raw_cell(row,program)
            assert v==Decimal(raw)
            return [v]
        vals=[]
        pieces=raw.strip().split(")")
        pieces=[p.strip().lstrip(",").strip() for p in pieces if p.strip()]
        assert len(pieces)==len(program)
        for part,typed in zip(pieces,program):
            op,rest=part.split("(",1)
            names=[z.strip() for z in rest.split(",")]
            assert len(names)==2 and op==typed[0]
            def arg(name,a):
                tag,key=a
                if name.startswith("#"):
                    assert tag=="ref" and int(name[1:])==key
                    return vals[key]
                if name.startswith("const_"):
                    assert tag=="const" and int(name[6:])==key
                    return Decimal(key)
                assert tag=="cell"
                val=raw_cell(row,key)
                assert Decimal(name)==val
                return val
            a,b=[arg(n,t) for n,t in zip(names,typed[1:])]
            if op=="add":v=a+b
            elif op=="subtract":v=a-b
            elif op=="multiply":v=a*b
            elif op=="divide":v=a/b
            else:raise AssertionError(op)
            vals.append(v)
        return vals


def check(values,ref):
    with localcontext() as c:
        c.prec=80
        return len(values)==len(ref) and all(
            unit==d.ZERO and abs(Decimal(n)/Decimal(den)-v)<=Decimal("1e-65")*max(1,abs(v))
            for (n,den,unit),v in zip(values,ref))


def publisher_ok(ref,answer):
    try:
        return abs(ref[-1]-Decimal(str(answer)))<=Decimal("0.000005")
    except InvalidOperation:
        return False


def suffix(program,cells,previous):
    values=copy.deepcopy(previous)
    for op,a,b in program[len(values):]:
        def arg(x):
            k,v=x
            if k=="ref":return Fraction(*values[v][:2])
            if k=="const":return Fraction(v)
            return Fraction(*cells[v][:2])
        x,y=arg(a),arg(b)
        if op=="add":z=x+y
        elif op=="subtract":z=x-y
        elif op=="multiply":z=x*y
        else:z=x/y
        values.append(d.quantity(z,d.ZERO))
    return values


def run(admitted,reuse):
    t=time.process_time(); w=time.perf_counter()
    child0=resource.getrusage(resource.RUSAGE_CHILDREN)
    counts=collections.Counter(); trace=[]; candidate_cpu=0.0; db_bytes=0
    crashed=0
    with tempfile.TemporaryDirectory() as root:
        for row,cells,programs in admitted:
            ident=hash_of(row["id"])
            path=Path(root)/(ident+".db")
            source=d.install(path,1,cells)
            prev=None; last=None; did_crash=False; accepted=0
            ann=row["annotation"]
            for i,(raw,p,answer) in enumerate(zip(ann["turn_program"],programs,ann["exe_ans_list"],strict=True)):
                task=ident+":"+str(i)
                ref=independently(row,raw,p)
                consistent=publisher_ok(ref,answer)
                if type(p) is str:
                    counts["literal_turns"]+=1
                    counts["literal_disagreement"]+=not consistent
                    assert check([cells[p]],ref)
                    prev=None
                    continue
                counts["arithmetic_turns"]+=1
                epoch=base.set_grant(path,task,True)
                b=dict(task=task,rev=1,epoch=epoch,version=1,source=source,program=p,unit=d.ZERO)
                assert d.authorize(path,b,d.sign(b))=="accepted"
                start=time.process_time()
                if reuse and prev is not None and prefix(prev["program"],p) and prev["source"]==source and d.read(path,prev["task"],prev):
                    values=suffix(p,cells,prev["values"])
                    counts["reused_handoffs"]+=1
                    counts["candidate_ops"]+=len(p)-len(prev["program"])
                else:
                    values=d.evaluate(p,cells)
                    counts["candidate_ops"]+=len(p)
                candidate_cpu+=time.process_time()-start
                if not check(values,ref):
                    counts["reference_mismatch"]+=1
                    prev=None
                    continue
                if not consistent:
                    counts["publisher_disagreement"]+=1
                    prev=None
                    continue
                r=d.make_receipt(b,values)
                other=copy.deepcopy(values);other[0][0]+=other[0][1]
                for bad in (rehash(r,task="wrong"),rehash(r,values=other),rehash(r,source="0"*64)):
                    assert d.publish(path,task,bad)=="held"
                    counts["mutants_held"]+=1
                    counts["terminal_only_wrong_accepts"]+=bad["values"][-1][:2]==r["values"][-1][:2]
                if not did_crash and crashed<12:
                    proc=subprocess.run([sys.executable,"-m","tools.x523_durable_dag","child",str(path),task,canon(r),"after"],
                                        timeout=15,capture_output=True,text=True)
                    assert proc.returncode==93,proc.stderr
                    crashed+=1;did_crash=True
                    assert d.read(path,task,r)
                    assert d.publish(path,task,r)=="reuse"
                    counts["exits_recovered"]+=1
                else:
                    assert d.publish(path,task,r)=="publish"
                assert d.read(path,task,r)
                assert d.publish(path,task,r)=="reuse"
                counts["accepted"]+=1
                counts["read_replayed"]+=1
                accepted+=1;prev=last=r
                trace.append([ident,i,r["digest"]])
            assert count_rows(path)==accepted
            if last is not None:
                d.install(path,2,cells)
                assert not d.read(path,last["task"],last)
                assert d.publish(path,last["task"],last)=="held"
                counts["stale_held"]+=1
            counts["dialogues_with_accept"]+=bool(accepted)
            db_bytes+=path.stat().st_size
    child1=resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(counts=dict(counts),digest=hash_of(sorted(trace)),candidate_cpu_s=candidate_cpu,
                parent_cpu_s=time.process_time()-t,child_cpu_s=child1.ru_utime+child1.ru_stime-child0.ru_utime-child0.ru_stime,
                wall_s=time.perf_counter()-w,db_bytes=db_bytes)


def main(source,dest):
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    t=time.process_time();w=time.perf_counter()
    with open(source,"rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==PIN
    with zipfile.ZipFile(source) as z:
        rows=json.loads(z.read("data/dev.json"))
    assert len(rows)==421
    admitted,screening=screen(rows)
    setup_cpu=time.process_time()-t;setup_wall=time.perf_counter()-w
    a=run(admitted,False);b=run(admitted,True)
    c=a["counts"];e=b["counts"]
    excluded={"candidate_ops","reused_handoffs"}
    normalized=lambda r:{k:v for k,v in r.items() if k not in excluded}
    n=c.get("accepted",0)
    gates=[len(admitted)>=20,e.get("reused_handoffs",0)>=20,
           c.get("reference_mismatch",0)==e.get("reference_mismatch",0)==0 and n>0,
           c.get("mutants_held")==3*n and c.get("stale_held")==c.get("dialogues_with_accept"),
           c.get("exits_recovered")==e.get("exits_recovered")==12 and c.get("read_replayed")==n,
           normalized(c)==normalized(e) and a["digest"]==b["digest"] and max(a["wall_s"],b["wall_s"])<=120]
    cost=lambda x:setup_cpu+x["parent_cpu_s"]+x["child_cpu_s"]
    result=dict(started_at=started,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                archive_sha256=PIN,screening=screening,cohort_digest=hash_of([hash_of(x[0]["id"]) for x in admitted]),
                setup_cpu_s=setup_cpu,setup_wall_s=setup_wall,direct=a,reuse=b,gates=gates,economic=cost(b)<=.9*cost(a))
    Path(dest).write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main(*sys.argv[1:])
