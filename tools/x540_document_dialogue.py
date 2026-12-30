"""Source-assisted, shared-document observation and calculation replay."""
import collections
import copy
import datetime
import hashlib
import json
import sys
import tempfile
import time
import zipfile
from decimal import Decimal,localcontext
from fractions import Fraction
from pathlib import Path

from runtime import calculation_dag as g,durable_dag as d,source_bound_dag as s,schema_reports as base
from runtime.persistent_worker import hash_of
from tools.x536_conversation_dag import PIN,check
from tools.x537_source_binding_audit import decimal_surface
from tools.x538_turn_evidence import parents,direct,all_candidates
from tools.x539_source_bound_dag import qualify,independent,rehash,child_publish


def qualified(row):
    raw=row["annotation"]["cur_program"].strip()
    if g.NUM.fullmatch(raw):
        support=parents(row)
        if support is None:raise g.Hold("parents")
        poss=direct(row,support)[Decimal(raw)]
        if len(poss)!=1:raise g.Hold("unresolved" if not poss else "ambiguous")
        a=next(iter(poss))
        return "observe",[list(a) for a in sorted(all_candidates(row)[Fraction(raw)])],[["observe",["address",list(a)]]]
    _,_,addresses,p=qualify(row)
    return "calculate",addresses,p


def typed(program,bindings):
    addr={tuple(b["address"]):k for k,b in bindings.items()}
    return [[step[0],*[["cell",addr[tuple(a[1])]] if a[0]=="address" else a for a in step[1:]]] for step in program]


def reference(doc,program):
    with localcontext() as ctx:
        ctx.prec=80;vals=[]
        for step in program:
            def arg(a):
                tag,key=a
                if tag=="ref":return vals[key]
                if tag=="const":return Decimal(key)
                f,i,j,k=key
                raw=doc[f][i][j] if f=="table" else doc[f][i][j:k]
                v=decimal_surface(raw)
                assert v is not None
                return v
            x=arg(step[1]);op=step[0]
            if op=="observe":vals.append(x);continue
            y=arg(step[2])
            vals.append({"add":lambda:x+y,"subtract":lambda:x-y,"multiply":lambda:x*y,"divide":lambda:x/y}[op]())
        return vals


def changed_doc(doc,targets,addresses,programs):
    # Try deterministic same-length digit perturbations to preserve every path.
    # Select without answer labels or measured performance; hold if none valid.
    for a in sorted(targets):
        f,i,j,k=a;raw=s.raw_at(doc,list(a))
        for off in reversed(range(len(raw))):
            if raw[off] not in "0123456789":continue
            replacement="1" if raw[off]!="1" else "2"
            mod=raw[:off]+replacement+raw[off+1:]
            new=copy.deepcopy(doc)
            if f=="table":new[f][i][j]=mod
            else:new[f][i]=new[f][i][:j]+mod+new[f][i][k:]
            try:
                bindings,cells=s.materialize(2,new,addresses)
                for p in programs:d.evaluate(typed(p,bindings),cells)
                return new,a
            except (ValueError,TypeError,KeyError,OverflowError):continue
    raise g.Hold("no_safe_revision")


def prepare(turns):
    groups=collections.defaultdict(list);counts=collections.Counter()
    for r in turns:
        ident,sep,idx=r["id"].rpartition("_")
        if not sep or not idx.isdigit() or int(idx)!=r["annotation"]["turn_ind"]:
            counts["invalid_turn_id"]+=1;continue
        groups[(ident,hash_of(s.source_fields(r)))].append((int(idx),r))
    bank=[];docs=set()
    for key,rows in sorted(groups.items(),key=lambda x:hash_of(x[0])):
        rows.sort(key=lambda x:x[0])
        if len({i for i,_ in rows})!=len(rows):
            counts["duplicate_turn"]+=1;continue
        if key[1] in docs:
            counts["duplicate_document"]+=1;continue
        if len(bank)>=24:
            counts["over_cap"]+=1;continue
        stages=[];addr=set();targets=set();holds=[]
        for i,r in rows:
            try:
                kind,aa,p=qualified(r)
                addr.update(tuple(a) for a in aa)
                targets.update(tuple(a[1]) for step in p for a in step[1:] if a[0]=="address")
                stages.append((i,r,kind,p))
            except (ValueError,TypeError,KeyError,OverflowError) as ex:
                holds.append((i,str(ex)))
        if {v[2] for v in stages}!={"observe","calculate"}:
            counts["not_mixed"]+=1;continue
        doc=s.source_fields(rows[0][1])
        addresses=[list(a) for a in sorted(addr)]
        try:
            new,a=changed_doc(doc,targets,addresses,[t[3] for t in stages])
        except g.Hold:
            counts["no_safe_revision"]+=1;continue
        docs.add(key[1]);counts["selected"]+=1
        bank.append((key,doc,new,a,addresses,stages,holds))
    counts["groups"]=len(groups)
    return bank,dict(counts)


def run(bank,reverse=False,backend=s,exit_publish=child_publish,finalize=None):
    counts=collections.Counter();traces=[];t=time.perf_counter()
    with tempfile.TemporaryDirectory() as root:
        for key,doc,new,edited,addresses,stages,holds in (reversed(bank) if reverse else bank):
            path=Path(root)/(hash_of(key)+".db");old={}
            epochs={i:base.set_grant(path,hash_of([key,i]),True) for i,_,_,_ in stages}
            for version,source in ((1,doc),(2,new)):
                digest,bindings,cells=backend.install(path,version,source,addresses)
                for i,why in holds:
                    # An unresolved turn has no signed contract.
                    assert backend.publish(path,hash_of([key,i]),{})=="held"
                    counts["unqualified_turn_held"]+=1
                for j,(i,row,kind,p) in enumerate(reversed(stages) if reverse else stages):
                    task=hash_of([key,i]);program=typed(p,bindings)
                    ref=reference(source,p)
                    if version==1:
                        if kind=="observe":
                            assert tuple(p[0][1][1][:2]) in parents(row)
                            assert ref==[Decimal(row["annotation"]["cur_program"].strip())]
                        else:assert ref==independent(row,p)
                    values=d.evaluate(program,cells);assert check(values,ref)
                    contract=dict(task=task,rev=version,epoch=epochs[i],version=version,source=digest,program=program,unit=d.ZERO)
                    if version==2:
                        prior=old[i]
                        assert not backend.read(path,task,prior) and backend.publish(path,task,prior)=="held"
                        counts["stale_held"]+=1
                        affected=any(tuple(x[1])==edited for step in p for x in step[1:] if x[0]=="address")
                        counts["affected" if affected else "unaffected"]+=1
                        counts["result_changed" if values[-1]!=prior["values"][-1] else "result_unchanged"]+=1
                        if not affected:assert values==prior["values"]
                    assert backend.authorize(path,contract,d.sign(contract))=="accepted"
                    r=d.make_receipt(contract,values)
                    for invalid in (rehash(r,source="0"*64),rehash(r,task="wrong"),rehash(r,program=[])):
                        assert backend.publish(path,task,invalid)=="held"
                        counts["mutants"]+=1
                    # Force exactly one exit per source revision and document.
                    if j==0:
                        code=exit_publish(path,task,r,"before" if version==1 else "after")
                        assert code==(77 if version==1 else 93)
                        if version==1:
                            assert not backend.read(path,task,r)
                        counts["exits"]+=1
                    assert backend.publish(path,task,r)==("reuse" if j==0 and version==2 else "publish")
                    assert backend.read(path,task,r) and backend.publish(path,task,r)=="reuse"
                    old[i]=r;counts[kind]+=1
                    traces.append((key,i,version,r))
                for i,why in holds:
                    task=hash_of([key,i])
                    assert backend.publish(path,task,rehash(r,task=task))=="held"
                    counts["sibling_forgery_held"]+=1
            # One scoped revocation must not invalidate other current turn receipts.
            victim=stages[0][0];task=hash_of([key,victim]);base.set_grant(path,task,False)
            assert not backend.read(path,task,old[victim])
            for i,_,_,_ in stages[1:]:
                assert backend.read(path,hash_of([key,i]),old[i])
                counts["sibling_current"]+=1
            counts["revocations"]+=1
            if finalize is not None:finalize(path)
    return dict(counts=dict(counts),digest=hash_of(sorted(traces)),wall_s=time.perf_counter()-t)


def main(source,dest):
    began=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with open(source,"rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==PIN
    with zipfile.ZipFile(source) as z:turns=json.loads(z.read("data/dev_turn.json"))
    bank,screen=prepare(turns);a=run(bank);b=run(bank,True);c=a["counts"];n=len(bank)
    total=c.get("observe",0)+c.get("calculate",0)
    gates=[len(turns)==1490 and n==24 and screen.get("invalid_turn_id",0)==0,
           c.get("observe",0)>=48 and c.get("calculate",0)>=48,
           c.get("stale_held",0)==total//2 and c.get("affected",0)>0 and c.get("unaffected",0)>0 and c.get("result_changed",0)>0,
           c.get("mutants",0)==3*total and c.get("revocations",0)==n and c.get("sibling_current",0)>0 and c.get("sibling_forgery_held",0)==c.get("unqualified_turn_held",0),
           c.get("exits",0)==2*n,
           a["digest"]==b["digest"] and c==b["counts"] and max(a["wall_s"],b["wall_s"])<=180]
    result=dict(started_at=began,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                source_sha256=PIN,screen=screen,selected=n,forward=a,reverse=b,gates=gates)
    Path(dest).write_text(json.dumps(result,sort_keys=True,indent=2)+"\n");print(json.dumps(result,indent=2))

if __name__=="__main__":main(*sys.argv[1:])
