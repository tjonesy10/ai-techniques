"""Retrospective ConvFinQA source-assisted reference contract replay."""
import collections
import copy
import datetime
import hashlib
import json
import os
import re
import sys
import tempfile
import time
import zipfile
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

from runtime import source_bound_dag as s, durable_dag as d, calculation_dag as g, schema_reports as base
from runtime.persistent_worker import canon, hash_of
from tools.x536_conversation_dag import PIN, STEP, check
from tools.x538_turn_evidence import parents, direct, all_candidates
from tools.x537_source_binding_audit import decimal_surface


def qualify(row):
    raw=row["annotation"]["cur_program"].strip()
    if g.NUM.fullmatch(raw):
        raise g.Hold("literal")
    p=parents(row)
    if p is None:
        raise g.Hold("parents")
    indexes=direct(row,p)
    full=all_candidates(row)
    available=set(); program=[]
    def binding(arg):
        t=arg.strip()
        if re.fullmatch(r"#\d+",t):
            return ["ref",int(t[1:])]
        if re.fullmatch(r"const_\d+",t):
            return ["const",int(t[6:])]
        if not g.NUM.fullmatch(t):
            raise g.Hold("operand")
        pos=indexes[Decimal(t)]
        if len(pos)!=1:
            raise g.Hold("unresolved" if not pos else "ambiguous")
        a=next(iter(pos))
        available.update(full[Fraction(t)])
        return ["address",list(a)]
    chunks=re.split(r"\),\s*",raw)
    for chunk in [z+")" for z in chunks[:-1]]+chunks[-1:]:
        m=STEP.fullmatch(chunk)
        if not m:
            raise g.Hold("syntax")
        program.append([m[1],binding(m[2]),binding(m[3])])
    addresses=sorted(available)
    doc=s.source_fields(row)
    bindings,cells=s.materialize(1,doc,[list(x) for x in addresses])
    p1=translate(program,bindings)
    d.evaluate(p1,cells)
    used={a[1][0] for step in program for a in step[1:] if a[0]=="address"}
    kind="mixed" if "table" in used and len(used)>1 else "table" if used=={"table"} else "prose"
    return kind,doc,[list(a) for a in addresses],program


def translate(program,bindings):
    by_addr={tuple(b["address"]):key for key,b in bindings.items()}
    return [[op,*[["cell",by_addr[tuple(a[1])]] if a[0]=="address" else a for a in (x,y)]]
            for op,x,y in program]


def independent(row,program):
    raw=row["annotation"]["cur_program"].strip()
    pieces=[part.strip().lstrip(",").strip() for part in raw.split(")") if part.strip()]
    assert len(pieces)==len(program)
    with localcontext() as ctx:
        ctx.prec=80
        vals=[]
        for part,step in zip(pieces,program):
            op,rest=part.split("(",1)
            assert op==step[0]
            def operand(t,a):
                t=t.strip()
                tag,x=a
                if t.startswith("#"):
                    assert tag=="ref" and x==int(t[1:])
                    return vals[x]
                if t.startswith("const_"):
                    assert tag=="const" and x==int(t[6:])
                    return Decimal(x)
                assert tag=="address" and tuple(x[:2]) in parents(row)
                f,i,j,k=x
                raw=row[f][i][j] if f=="table" else row[f][i][j:k]
                v=decimal_surface(raw)
                assert v==Decimal(t)
                return v
            a,b=[operand(t,x) for t,x in zip(rest.split(","),step[1:],strict=True)]
            vals.append({"add":lambda:a+b,"subtract":lambda:a-b,"multiply":lambda:a*b,"divide":lambda:a/b}[op]())
        return vals


def select(turns):
    claimed=set(); counts=collections.Counter(); bank=[]
    for i,row in sorted(enumerate(turns),key=lambda x:hash_of([x[1]["id"],x[0]])):
        try:
            kind,doc,addresses,program=qualify(row)
        except (ValueError,TypeError,KeyError,OverflowError) as e:
            counts["hold:"+str(e)]+=1
            continue
        h=hash_of(doc)
        if h in claimed:
            counts["duplicate_document"]+=1
            continue
        if counts[kind]>=16:
            counts["over_cap"]+=1
            continue
        counts[kind]+=1;claimed.add(h)
        bank.append((i,row,kind,doc,addresses,program))
    return bank,dict(counts)


def rehash(r,**updates):
    b=dict(r,**updates);b.pop("digest",None)
    return dict(b,digest=hash_of(b))


def child_publish(path,task,receipt,mode):
    pid=os.fork()
    if pid==0:
        s.publish(path,task,receipt,mode)
        os._exit(99)
    _,status=os.waitpid(pid,0)
    return os.waitstatus_to_exitcode(status)


def run(bank,reverse=False):
    start=time.perf_counter();cpu=time.process_time()
    counts=collections.Counter(); trace=[]
    with tempfile.TemporaryDirectory() as root:
        for i,row,kind,doc,addresses,source_program in (reversed(bank) if reverse else bank):
            task=hash_of([i,row["id"]])
            path=Path(root)/(task+".db")
            reference=independent(row,source_program)
            epoch=base.set_grant(path,task,True)
            old=None
            for version in (1,2):
                changed=copy.deepcopy(doc)
                if version==2:
                    changed["post_text"].append("A new source revision.")
                src,bindings,cells=s.install(path,version,changed,addresses)
                p=translate(source_program,bindings)
                contract=dict(task=task,rev=version,epoch=epoch,version=version,source=src,program=p,unit=d.ZERO)
                assert s.authorize(path,contract,d.sign(contract))=="accepted"
                values=d.evaluate(p,cells)
                assert check(values,reference)
                r=d.make_receipt(contract,values)
                if old:
                    assert s.publish(path,task,old)=="held" and not s.read(path,task,old)
                    assert s.authorize(path,old_contract,d.sign(old_contract))=="held"
                    counts["stale_unchanged_value"]+=1
                for step in p:
                    for a in step[1:]:
                        if a[0]!="cell":continue
                        k=a[1]; b=bindings[k]; f,x,y,z=b["address"]
                        raw=changed[f][x][y] if f=="table" else changed[f][x][y:z]
                        assert b["raw"]==hash_of(raw) and b["document"]==hash_of(changed)
                        assert Fraction(decimal_surface(raw))==Fraction(*cells[k][:2])
                        counts["independent_address_checks"]+=1
                # Reject a candidate using a different equally-valued observed address,
                # even if it computes the same output. No signature on candidate.
                swapped=copy.deepcopy(p)
                for step in swapped:
                    for a in step[1:]:
                        if a[0]=="cell":
                            other=next((k for k,v in sorted(cells.items()) if k!=a[1] and v==cells[a[1]]),None)
                            if other:
                                a[1]=other
                                break
                    else:continue
                    if swapped!=p:break
                if swapped!=p:
                    assert d.evaluate(swapped,cells)==values
                    assert s.publish(path,task,rehash(r,program=swapped))=="held"
                    counts["equal_value_wrong_address"]+=1
                bad=copy.deepcopy(values);bad[-1][0]+=bad[-1][1]
                for altered in (rehash(r,source="0"*64),rehash(r,contract="0"*64),rehash(r,values=bad),
                                rehash(r,version=version+1),rehash(r,task="other")):
                    assert s.publish(path,task,altered)=="held"
                    counts["mutants"]+=1
                if version==1:
                    assert child_publish(path,task,r,"before")==77
                    assert not s.read(path,task,r)
                    counts["precommit_exit"]+=1
                    assert s.publish(path,task,r)=="publish"
                else:
                    assert child_publish(path,task,r,"after")==93
                    assert s.publish(path,task,r)=="reuse"
                    counts["postcommit_exit"]+=1
                assert s.read(path,task,r) and s.publish(path,task,r)=="reuse"
                counts["accepted"]+=1
                trace.append((i,version,r))
                old=r;old_contract=contract
            base.set_grant(path,task,False)
            assert not s.read(path,task,r) and s.publish(path,task,r)=="held"
            base.set_grant(path,task,True)
            assert not s.read(path,task,r) and s.publish(path,task,r)=="held"
            counts["revoked_restored"]+=1
    return dict(counts=dict(counts),digest=hash_of(sorted(trace)),wall_s=time.perf_counter()-start,cpu_s=time.process_time()-cpu)


def main(source,dest):
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with open(source,"rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==PIN
    with zipfile.ZipFile(source) as z:
        turns=json.loads(z.read("data/dev_turn.json"))
    bank,screen=select(turns)
    a=run(bank);b=run(bank,True)
    c=a["counts"];n=len(bank)
    gates=[len(turns)==1490 and all(screen.get(k,0)>=8 for k in ("table","prose","mixed")),
           c.get("accepted",0)==2*n and c.get("independent_address_checks",0)>0,
           c.get("mutants",0)==10*n and c.get("equal_value_wrong_address",0)>0,
           c.get("stale_unchanged_value",0)==n and c.get("revoked_restored",0)==n,
           c.get("precommit_exit",0)==n and c.get("postcommit_exit",0)==n,
           a["digest"]==b["digest"] and c==b["counts"] and max(a["wall_s"],b["wall_s"])<=180]
    result=dict(started_at=started,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                source_sha256=PIN,selected=n,screen=screen,forward=a,reverse=b,gates=gates)
    Path(dest).write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main(*sys.argv[1:])
