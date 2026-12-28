"""Actual SQLite/HMAC/Rust gate integration, with separate expectation model."""
import argparse, copy, hashlib, itertools, json, os, resource, sqlite3, subprocess, sys, tempfile, time
from pathlib import Path
from runtime.verified.adapters import authenticated_receipt_fixture as f

MODES=("active","denied","stale","other_actor")
CANDIDATES=("correct","cross_scope","cross_provider","wrong_payload","competing","missing_observation","wrong_key","forged")
FAULTS=("empty","wrong","multi","nonzero","false_first")

def independent_envelope(name):
    ids={"correct":(1,1,1,101),"cross_scope":(1,2,1,102),"cross_provider":(2,1,1,103),
         "wrong_payload":(1,1,1,104),"competing":(1,1,1,105),"missing_observation":(1,1,1,106),
         "wrong_key":(1,1,2,107),"forged":(1,1,1,101)}
    p,s,k,e=ids[name]
    digest=hashlib.sha256(b"different product" if name=="wrong_payload" else b"synthetic work product").digest()
    data=b"ai-techniques/receipt/v1\0"+b"".join(x.to_bytes(8,"big") for x in (p,s,k))+digest+e.to_bytes(8,"big")
    key=(b"public-fixture-key-one" if p==1 else b"public-fixture-key-two").ljust(64,b"\0")
    tag=hashlib.sha256(bytes(x^0x5c for x in key)+hashlib.sha256(bytes(x^0x36 for x in key)+data).digest()).hexdigest()
    return [p,s,k,digest.hex(),e,"0"*64 if name=="forged" else tag]

def released(status,name,first,rev):
    return dict(status=status,receipt=independent_envelope(name),first_read_rev=first,release_read_rev=rev)

def row(name,rev):return [independent_envelope(name)+[rev]]

def expected_matrix(prior,mode,name):
    before=row("correct",1) if prior else []
    after=before
    if mode!="active":result={"status":"hold_read"}
    elif name not in ("correct","competing"):result={"status":"invalid_evidence"}
    elif prior and name=="competing":result={"status":"conflict"}
    elif prior:result=released("replay",name,1,2)
    else:result=released("first",name,2,2);after=row(name,2)
    if after and after[0][4]==105:
        retry={"status":"conflict"};final=after
    elif after:
        retry=released("replay","correct",after[0][-1],3);final=after
    else:
        retry=released("first","correct",3,3);final=row("correct",3)
    return dict(before=before,result=result,after=after,retry=retry,final=final)

def expected_trace():
    out=[]
    for prior,mode,name in itertools.product((False,True),MODES,CANDIDATES):
        out.append(dict(kind="matrix",prior=prior,mode=mode,name=name,**expected_matrix(prior,mode,name)))
    for prior,mode in itertools.product((False,True),("active","denied")):
        out.append(dict(kind="crash",prior=prior,mode=mode,exit=93,stdout="",after=row("correct",1),
            result=released("replay","correct",1,2) if mode=="active" else {"status":"hold_read"},
            retry=released("replay","correct",1,3),final=row("correct",1)))
    for prior,mode in itertools.product((False,True),("before","while")):
        if mode=="before":
            result={"status":"hold_read"};after=row("correct",1) if prior else [];busy=False
        else:
            result=released("replay" if prior else "first","correct",1,1);after=row("correct",1);busy=True
        out.append(dict(kind="lock",prior=prior,mode=mode,busy=busy,result=result,after=after,
            denied={"status":"hold_read"},retry=released("replay" if after else "first","correct",1 if after else 3,3),
            final=after or row("correct",3)))
    for fault in FAULTS:out.append(dict(kind="fault",fault=fault,result={"status":"kernel_error"},after=[],
        retry=released("first","correct",1,1),final=row("correct",1)))
    out.append(dict(kind="immutability",rejected=[True]*6,final=row("correct",1)))
    return out

def audit(trace):
    expected=expected_trace()
    if len(trace)!=len(expected):raise ValueError("census")
    for i,(got,want) in enumerate(zip(trace,expected)):
        if got!=want:raise ValueError(f"row {i}: {got!r} != {want!r}")

def run(gate):
    out=[]
    def setup(directory,prior):
        l,p=Path(directory)/"local.db",Path(directory)/"provider.db"
        env=f.initialize(l,p)
        def publish(name="correct",actor=1,**kw):return f.publish(l,p,kw.pop("gate",gate),(1,1,1),actor,env[name],**kw)
        if prior:publish()
        return l,p,publish
    for prior,mode,name in itertools.product((False,True),MODES,CANDIDATES):
        with tempfile.TemporaryDirectory() as d:
            l,p,pub=setup(d,prior);before=f.snapshot(l)
            f.change_policy(p,2,"active" if mode=="other_actor" else mode)
            result=pub(name,actor=2 if mode=="other_actor" else 1);after=f.snapshot(l)
            f.change_policy(p,3,"active");retry=pub()
            out.append(dict(kind="matrix",prior=prior,mode=mode,name=name,before=before,result=result,after=after,retry=retry,final=f.snapshot(l)))
    for prior,mode in itertools.product((False,True),("active","denied")):
        with tempfile.TemporaryDirectory() as d:
            l,p,pub=setup(d,prior)
            c=subprocess.run([sys.executable,"-m","tools.x435_authenticated_audit","crash",str(l),str(p),str(gate)],capture_output=True,text=True,timeout=10)
            after=f.snapshot(l)
            f.change_policy(p,2,mode);result=pub()
            f.change_policy(p,3,"active");retry=pub()
            out.append(dict(kind="crash",prior=prior,mode=mode,exit=c.returncode,stdout=c.stdout,after=after,result=result,retry=retry,final=f.snapshot(l)))
    for prior,mode in itertools.product((False,True),("before","while")):
        with tempfile.TemporaryDirectory() as d:
            l,p,pub=setup(d,prior);busy=False
            def hook():
                nonlocal busy
                c=sqlite3.connect(p,timeout=0,isolation_level=None)
                try:c.execute("BEGIN IMMEDIATE")
                except sqlite3.OperationalError as exc:
                    if exc.sqlite_errorcode!=sqlite3.SQLITE_BUSY:raise
                    busy=True
                finally:c.close()
            if mode=="before":f.change_policy(p,2,"denied")
            result=pub(hook=hook if mode=="while" else None);after=f.snapshot(l)
            if mode=="while":f.change_policy(p,2,"denied")
            denied=pub();f.change_policy(p,3,"active");retry=pub()
            out.append(dict(kind="lock",prior=prior,mode=mode,busy=busy,result=result,after=after,denied=denied,retry=retry,final=f.snapshot(l)))
    for fault in FAULTS:
        with tempfile.TemporaryDirectory() as d:
            l,p,pub=setup(d,False)
            stub=Path(d)/"fault";stub.write_text("#!/bin/sh\n"+{
                "empty":"exit 0","wrong":"printf 'replay\\n'","multi":"printf 'first\\nfirst\\n'",
                "nonzero":"printf 'first\\n'; exit 2","false_first":"printf 'first\\n'"}[fault]+"\n")
            stub.chmod(0o755)
            result=pub("forged" if fault=="false_first" else "correct",gate=stub);after=f.snapshot(l)
            retry=pub()
            out.append(dict(kind="fault",fault=fault,result=result,after=after,retry=retry,final=f.snapshot(l)))
    with tempfile.TemporaryDirectory() as d:
        l,p,pub=setup(d,True);rejected=[]
        for path,table in ((l,"dispatch"),(l,"settled"),(p,"observed")):
            for stmt in (f"UPDATE {table} SET payload='tampered'",f"DELETE FROM {table}"):
                c=f.connect(path)
                try:c.execute(stmt);rejected.append(False)
                except sqlite3.IntegrityError:rejected.append(True)
                finally:c.close()
        out.append(dict(kind="immutability",rejected=rejected,final=f.snapshot(l)))
    return out

def main():
    if len(sys.argv)>1 and sys.argv[1]=="crash":
        l,p,g=sys.argv[2:];f.publish(l,p,g,(1,1,1),1,independent_envelope("correct"),crash=True)
        raise SystemExit("did not crash")
    ap=argparse.ArgumentParser();ap.add_argument("--gate",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);args=ap.parse_args()
    start=time.perf_counter();cpu=time.process_time();child=resource.getrusage(resource.RUSAGE_CHILDREN)
    trace=run(args.gate.resolve());audit(trace)
    repeat=run(args.gate.resolve());audit(repeat);assert repeat==trace
    corruptions=[]
    for field,value,i in (("result",{"status":"first"},8),("result",{"status":"hold_read","receipt":["leak"]},8),("final",[["altered"]],0)):
        bad=copy.deepcopy(trace);bad[i][field]=value
        try:audit(bad)
        except ValueError:corruptions.append(True)
        else:corruptions.append(False)
    assert all(corruptions)
    args.out.mkdir(parents=True,exist_ok=True)
    data=json.dumps(trace,sort_keys=True,separators=(",",":"))+"\n";(args.out/"trace.json").write_text(data)
    end=resource.getrusage(resource.RUSAGE_CHILDREN)
    metrics=dict(histories=len(trace),matrix=64,crashes=4,locks=4,busy=sum(x.get("busy",False) for x in trace),faults=5,immutable_rejected=6,
        corruptions_rejected=sum(corruptions),repeat_exact=True,trace_sha256=hashlib.sha256(data.encode()).hexdigest(),
        wall_s=time.perf_counter()-start,self_cpu_s=time.process_time()-cpu,child_cpu_s=end.ru_utime+end.ru_stime-child.ru_utime-child.ru_stime)
    (args.out/"metrics.json").write_text(json.dumps(metrics,indent=2)+"\n");print(json.dumps(metrics))
if __name__=="__main__":main()
