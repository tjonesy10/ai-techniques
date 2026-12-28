"""Actual exits and separate closed-form oracle for opaque provider recovery."""
import argparse
import itertools
import json
import multiprocessing as mp
import pathlib
import sqlite3
import tempfile

from x414_shared_cap_audit import fixture
from opaque_effect_fixture import advance, reconcile, connect, OPAQUE, LOCAL, MARKER

CASES = tuple(itertools.product((0,1,2), (0,1), ("normal","marker","provider","settlement")))

def worker(l,p,binary,g,q,cap,mode,pipe):
    pipe.send(advance(l,p,binary,g,q,cap,mode))
    pipe.close()

def run(binary):
    ctx = mp.get_context("spawn")
    for cap,write,mode in CASES:
        with tempfile.TemporaryDirectory() as td:
            l,p = (str(pathlib.Path(td)/f"{x}.db") for x in ("local","provider"))
            ka,ga,qa,pa = fixture("run","A")
            kb,gb,qb,pb = fixture("run","B")
            with connect(p, OPAQUE) as c:
                c.executemany("INSERT INTO authority VALUES(?,?,?,'1')",[(ka,1,write),(kb,1,1)])
            def snap():
                with connect(l, LOCAL+MARKER) as lc, sqlite3.connect(p) as pc:
                    def get(table):
                        rows = lc.execute(f"SELECT k,payload FROM {table} ORDER BY k").fetchall()
                        assert all({ka:pa,kb:pb}[k] == v for k,v in rows)
                        return ["A" if k==ka else "B" for k,_ in rows]
                    rows = pc.execute("SELECT seq,k,payload FROM observed ORDER BY seq").fetchall()
                    assert all({ka:pa,kb:pb}[k] == v for _,k,v in rows)
                    return dict(intents=get("intents"),markers=get("dispatches"),settlements=get("settlements"),
                                effects=["A" if k==ka else "B" for _,k,_ in rows],
                                cap=lc.execute("SELECT cap FROM effect_pool").fetchone()[0])
            par,ch = ctx.Pipe()
            proc = ctx.Process(target=worker,args=(l,p,binary,ga,qa,cap,mode,ch))
            proc.start();ch.close()
            proc.join(12)
            if proc.is_alive():
                proc.kill();proc.join();raise RuntimeError("worker timeout")
            exitcode = proc.exitcode
            first = par.recv() if exitcode==0 else None
            par.close()
            initial=snap()
            retry=advance(l,p,binary,ga,qa,cap,"normal")
            assert snap()==initial
            second=advance(l,p,binary,gb,qb,cap,"normal")
            before=snap()
            # Actual provider effect IDs are private in the ordinary channel;
            # only this trusted test auditor enumerates them.
            with sqlite3.connect(p) as c:
                ids=dict(c.execute("SELECT k,seq FROM observed"))
                c.execute("UPDATE authority SET read_ok=0,write_ok=0 WHERE k=?",(ka,))
            seq=ids.get(ka,999)
            wrong_payload=reconcile(l,p,ka,pa+b"x",seq)
            revoked=reconcile(l,p,ka,pa,seq)
            assert snap()==before
            with sqlite3.connect(p) as c:c.execute("UPDATE authority SET read_ok=1 WHERE k=?",(ka,))
            wrong_seq=reconcile(l,p,ka,pa,ids.get(kb,999))
            assert snap()==before
            evidence=reconcile(l,p,ka,pa,seq)
            final=snap()
            repeats=[advance(l,p,binary,g,q,cap,"normal") for g,q in ((ga,qa),(gb,qb))]
            assert snap()==final
            mismatch=advance(l,p,binary,ga,qa,(cap+1)%3,"normal")
            assert snap()==final
            rejected=0
            with sqlite3.connect(l) as c:
                for sql in ("UPDATE dispatches SET payload=x'01'","DELETE FROM dispatches"):
                    try:c.execute(sql)
                    except sqlite3.IntegrityError:rejected+=1
            assert snap()==final
            yield dict(cap=cap,write=write,mode=mode,exit=exitcode,first=first,initial=initial,retry=retry,
                       second=second,before=before,wrong_payload=wrong_payload,revoked=revoked,wrong_seq=wrong_seq,
                       evidence=evidence,final=final,repeats=repeats,mismatch=mismatch,immutable=rejected)

def oracle(cap,write,mode):
    a=cap>0; b=cap==2
    happened=a and write==1 and mode!="marker"
    acknowledged=happened and mode!="provider"
    ex=91 if a and mode=="marker" else 92 if happened and mode=="provider" else 93 if happened and mode=="settlement" else 0
    first=None if ex else "budget" if not a else "denied" if not happened else "settled"
    initial=dict(cap=cap,intents=["A"] if a else [],markers=["A"] if a else [],
                 effects=["A"] if happened else [],settlements=["A"] if acknowledged else [])
    before={**initial}
    if b:before={k:(v+["B"] if isinstance(v,list) else v) for k,v in initial.items()}
    final={**before,"settlements":sorted(set(before["settlements"]) | ({"A"} if happened else set()))}
    return dict(cap=cap,write=write,mode=mode,exit=ex,first=first,initial=initial,
                retry="settled" if acknowledged else "hold_unknown" if a else "budget",
                second="settled" if b else "budget",before=before,wrong_payload="invalid_evidence",
                revoked="hold_read" if a else "invalid_evidence",wrong_seq="invalid_evidence",
                evidence="settled" if happened else "invalid_evidence",final=final,
                repeats=["settled" if happened else "hold_unknown" if a else "budget","settled" if b else "budget"],
                mismatch="cap_conflict",immutable=2 if a else 0)

def audit(rows):
    assert len(rows)==len(CASES)
    for row,case in zip(rows,CASES,strict=True):
        assert row==oracle(*case),(row,oracle(*case))

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["run","audit"]);p.add_argument("file")
    p.add_argument("--bin",default="/tmp/verified-eval");a=p.parse_args();out=pathlib.Path(a.file)
    if a.mode=="run":
        rows=list(run(a.bin));out.write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    else:rows=[json.loads(s) for s in out.read_text().splitlines()]
    audit(rows)
    bad=0
    for field,val in [("evidence","settled"),("exit",91),("immutable",2)]:
        corrupt=rows.copy();corrupt[0]=dict(corrupt[0],**{field:val})
        try:audit(corrupt)
        except AssertionError:bad+=1
    # Counterfactuals only for indistinguishable marker/provider abrupt exits.
    ambiguous=[r for r in rows if r["exit"] in (91,92)]
    m=dict(cases=len(rows),exits=sum(r["exit"]!=0 for r in rows),ambiguous=len(ambiguous),
           blind_retry_duplicate=sum("A" in r["initial"]["effects"] for r in ambiguous),
           assume_success_false=sum("A" not in r["initial"]["effects"] for r in ambiguous),
           exact_effects=sum(len(r["final"]["effects"]) for r in rows),
           settlements=sum(len(r["final"]["settlements"]) for r in rows),
           unknown=sum("A" in r["final"]["markers"] and "A" not in r["final"]["settlements"] for r in rows),
           cap_conflicts=sum(r["mismatch"]=="cap_conflict" for r in rows),
           immutable=sum(r["immutable"] for r in rows),corruptions_rejected=bad)
    m["gates"]=[len(rows)==24,m["exits"]==8,m["ambiguous"]==6,
                m["exact_effects"]==m["settlements"],
                m["cap_conflicts"]==24 and m["immutable"]==32,
                m["corruptions_rejected"]==3,
                all(len(r["final"]["markers"])<=r["cap"] for r in rows)]
    m["gates_passed"]=sum(m["gates"])
    print(json.dumps(m,sort_keys=True))

if __name__=="__main__":main()
