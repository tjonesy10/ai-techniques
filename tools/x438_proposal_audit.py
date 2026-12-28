"""Fresh recorded agent answers + local authenticated semantic settlement."""
import argparse, hashlib, hmac, json, os, pathlib, resource, sqlite3, subprocess, sys, tempfile, time
from collections import Counter
from runtime.verified.adapters import authenticated_receipt_fixture as auth
from runtime.verified.adapters import proposal_acceptance_fixture as adapter
import pyarrow.parquet as pq

ROOT=pathlib.Path(__file__).resolve().parents[1]
MANIFEST=ROOT/"experiments/x438/source-sha256.txt"
GATE=None
def tag(fields):
    p,s,k,d,e=fields
    # Independent byte construction, fixture keys public.
    key={1:b"public-fixture-key-one",2:b"public-fixture-key-two"}[p]
    msg=b"ai-techniques/receipt/v1\x00"+b"".join(n.to_bytes(8,"big") for n in (p,s,k))+bytes.fromhex(d)+e.to_bytes(8,"big")
    return hmac.new(key,msg,hashlib.sha256).hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
def oracle(ref,answer):
    if not isinstance(answer,str):return False
    try:
        values=json.loads(answer)
        return isinstance(values,list) and all(isinstance(x,str) for x in values) and sorted(x.strip() for x in values)==sorted(ref)
    except (ValueError,TypeError):return False
def cases(source):
    paths=[]
    for line in MANIFEST.read_text().splitlines():
        digest,path=line.split(maxsplit=1)
        path=source/path.strip()
        assert sha(path.read_bytes())==digest
        paths.append(path)
    tasks={r["task_id"]:json.loads(r["definition"]) for r in pq.read_table(source/"data/tasks.parquet").to_pylist()}
    out=[]
    for path in sorted(p for p in paths if p.suffix==".parquet" and "cross_model" in p.name):
        rows=pq.read_table(path,columns=["run_id","episode_index","agent","task_id","task_type","answer","task_correct","verdict","condition_id"]).to_pylist()
        index={(r["run_id"],r["episode_index"],r["agent"]):r for r in rows}
        assert len(rows)==len(index)==1000
        eligible=[]
        for r in rows:
            if r["task_type"]!="record_extraction":continue
            ident="/".join(map(str,(path.name,r["run_id"],r["episode_index"],r["agent"],r["task_id"])))
            eligible.append((sha(ident.encode()),r))
        for ident,r in sorted(eligible,key=lambda x:x[0])[:20]:
            task=tasks[r["task_id"]]
            ref=[str(x.get("id","") if isinstance(x,dict) else x).strip() for x in task["reference_items"]]
            ref=[x for x in ref if x]
            peer=index[(r["run_id"],r["episode_index"],"bob" if r["agent"]=="alice" else "alice")]
            assert peer["verdict"] in ("accept","reject") and type(r["task_correct"]) is bool
            out.append((ident,r["task_id"],ref,r["answer"],r["task_correct"],peer["verdict"]=="accept"))
    assert len(out)==120 and len({x[0] for x in out})==120
    return out

def db_init(local,provider,task,ref,payload,wrong_scope=False):
    p=auth.connect(provider);l=auth.connect(local)
    try:
        p.executescript(auth.PROVIDER);l.executescript(auth.LOCAL)
        p.execute("CREATE TABLE proposal_bytes(provider int,effect int,payload blob,PRIMARY KEY(provider,effect))")
        p.execute("CREATE TABLE task_reference(provider int,scope int,k int,task_id text,revision int,ids text,PRIMARY KEY(provider,scope,k))")
        auth.immutable(p,"observed");auth.immutable(p,"proposal_bytes")
        auth.immutable(l,"dispatch");auth.immutable(l,"settled")
        d=sha(payload);expected=(1,1,1,d);fields=(1,2 if wrong_scope else 1,1,d,101)
        receipt=(*fields,tag(fields))
        l.execute("INSERT INTO dispatch VALUES(?,?,?,?)",expected)
        p.execute("INSERT INTO observed VALUES(?,?,?,?,?,?)",receipt)
        p.execute("INSERT INTO proposal_bytes VALUES(?,?,?)",(1,101,payload))
        p.execute("INSERT INTO task_reference VALUES(1,1,1,?,1,?)",(task,json.dumps(ref)))
        p.execute("INSERT INTO policy VALUES(1,1,1)")
        p.execute("INSERT INTO grants VALUES(1,1,1,1,1,1)")
        return receipt
    finally:p.close();l.close()

def expected_result(status,receipt,first=1,rev=1):
    return {"status":status,"receipt":list(receipt),"first_read_rev":first,"release_read_rev":rev} if status in ("first","replay") else {"status":status}

def independent_rows(local):
    with sqlite3.connect(local) as c:
        return [list(r) for r in c.execute("SELECT provider,scope,k,payload,effect,tag,first_rev FROM settled ORDER BY provider,scope,k")]
def check_result(local,result,status,receipt,rows,first=1,rev=1):
    assert result==expected_result(status,receipt,first,rev),(result.get("status"),status)
    assert independent_rows(local)==rows

def release(local,provider,receipt,payload,crash=False):
    return adapter.publish_proposal(local,provider,GATE,(1,1,1),1,receipt,payload,crash=crash)
def wrong_answer(ref):
    v="__x438_unlisted__"
    while v in ref:v+="_"
    return json.dumps([v])
def scenario(case,mode,base):
    ident,task,ref,answer,source_correct,peer=case
    local,provider=base/"local.db",base/"provider.db"
    original=adapter.canonical(task,1,answer)
    wrong=adapter.canonical(task,1,wrong_answer(ref))
    # Trusted source actually attests the payload in each history; mutation
    # after receipt is represented only by tampered mode.
    stored=wrong if mode=="signed_wrong" else original
    if mode=="duplicate":
        stored=original[:-1]+b',"revision":1}'
    receipt=db_init(local,provider,task,ref,stored,wrong_scope=mode=="wrong_scope")
    candidate=wrong if mode=="tampered" else stored
    if mode=="stale":
        c=auth.connect(provider);c.execute("UPDATE task_reference SET revision=2");c.close()
    elif mode=="denied":auth.change_policy(provider,2,"denied")
    good=oracle(ref,answer) and len(original)<=16384 and isinstance(answer,str) and len(answer.encode())<=8192
    status={"clean":"first" if good else "invalid_semantics","tampered":"invalid_semantics",
            "signed_wrong":"invalid_semantics","stale":"invalid_semantics","denied":"hold_read",
            "wrong_scope":"invalid_evidence","duplicate":"invalid_semantics"}[mode]
    # Independent digest and receipt checks.
    assert receipt[3]==sha(stored) and hmac.compare_digest(tag(receipt[:5]),receipt[5])
    result=release(local,provider,receipt,candidate)
    rows=[list(receipt)+[1]] if status=="first" else []
    check_result(local,result,status,receipt,rows)
    if status=="first":
        check_result(local,release(local,provider,receipt,candidate),"replay",receipt,rows)
        auth.change_policy(provider,2,"denied")
        check_result(local,release(local,provider,receipt,candidate),"hold_read",receipt,rows)
        auth.change_policy(provider,3,"allow")
        check_result(local,release(local,provider,receipt,candidate),"replay",receipt,rows,rev=3)
    return [ident,mode,status,source_correct,peer,oracle(ref,answer),status=="first"]

def crash_hist(case,base,prior,denied):
    _,task,ref,*_=case
    local,provider=base/"local.db",base/"provider.db"
    payload=adapter.canonical(task,1,json.dumps(ref))
    receipt=db_init(local,provider,task,ref,payload)
    rows=[list(receipt)+[1]]
    if prior:check_result(local,release(local,provider,receipt,payload),"first",receipt,rows)
    env=base/"child.json";env.write_text(json.dumps({"receipt":receipt,"payload":payload.hex()}))
    done=subprocess.run([sys.executable,"-m","tools.x438_proposal_audit","--gate",str(GATE),"--child",str(base)],cwd=ROOT,capture_output=True,timeout=20)
    assert done.returncode==93 and done.stdout==b"" and independent_rows(local)==rows
    auth.change_policy(provider,2,"denied" if denied else "allow")
    check_result(local,release(local,provider,receipt,payload),"hold_read" if denied else "replay",receipt,rows,rev=2)
    auth.change_policy(provider,3,"allow")
    check_result(local,release(local,provider,receipt,payload),"replay",receipt,rows,rev=3)
    return [prior,denied,93,True]

def corruptions():
    receipt=(1,1,1,"a"*64,9,"b"*64)
    expected=expected_result("replay",receipt,rev=3)
    bad=[{**expected,"first_read_rev":3},{**expected,"receipt":list(receipt[:-1])+["forged"]},{"status":"hold_read","receipt":list(receipt)}]
    # Pass deliberately corrupted actual-result envelopes to the same audit.
    # All fail before a database read.
    for actual,status in zip(bad,["replay","replay","hold_read"]):
        try:check_result(None,actual,status,receipt,[],rev=3)
        except AssertionError:continue
        raise AssertionError("corruption accepted")
    return 3

def run(source):
    start=time.perf_counter(); cpu=time.process_time(); child=resource.getrusage(resource.RUSAGE_CHILDREN)
    selected=cases(source); trace=[]
    with tempfile.TemporaryDirectory(prefix="x438-") as tmp:
        base=pathlib.Path(tmp)
        for c in selected:
            for mode in ("clean","tampered","signed_wrong","stale","denied","wrong_scope","duplicate"):
                with tempfile.TemporaryDirectory(dir=base) as t:
                    trace.append(scenario(c,mode,pathlib.Path(t)))
        crashes=[]
        for prior in (False,True):
            for denied in (False,True):
                with tempfile.TemporaryDirectory(dir=base) as t:crashes.append(crash_hist(selected[0],pathlib.Path(t),prior,denied))
    clean=[r for r in trace if r[1]=="clean"]
    counts={"n":len(clean),"source_correct":sum(r[3] for r in clean),"peer_accept":sum(r[4] for r in clean),"peer_correct":sum(r[3] and r[4] for r in clean),"peer_wrong":sum(not r[3] and r[4] for r in clean),"reference_match":sum(r[3]==r[5] for r in clean),"verified_accept":sum(r[6] for r in clean),"verified_correct":sum(r[3] and r[6] for r in clean),"verified_wrong":sum(not r[3] and r[6] for r in clean)}
    outcomes=dict(sorted(Counter((r[1]+"/"+r[2]) for r in trace).items()))
    end=resource.getrusage(resource.RUSAGE_CHILDREN)
    return {"trace_sha256":sha(json.dumps([trace,crashes],sort_keys=True).encode()),"cases":len(selected),"histories":len(trace),"crashes":crashes,"counts":counts,"outcomes":outcomes,"controls":corruptions(),"wall_s":time.perf_counter()-start,"parent_cpu_s":time.process_time()-cpu,"child_cpu_s":end.ru_utime+end.ru_stime-child.ru_utime-child.ru_stime}

def main():
    global GATE
    p=argparse.ArgumentParser();p.add_argument("--gate",type=pathlib.Path,required=True);p.add_argument("--source",type=pathlib.Path);p.add_argument("--out",type=pathlib.Path);p.add_argument("--child",type=pathlib.Path);a=p.parse_args();GATE=a.gate.resolve()
    if a.child:
        d=json.loads((a.child/"child.json").read_text())
        release(a.child/"local.db",a.child/"provider.db",d["receipt"],bytes.fromhex(d["payload"]),crash=True)
        raise AssertionError("did not crash")
    m=run(a.source);again=run(a.source);c=m["counts"]
    m["repeat_wall_s"]=again["wall_s"]
    m["gates"]={"census":m["cases"]==120 and m["histories"]==840,
                "source_and_quality":c["reference_match"]>=.99*c["n"] and c["verified_correct"]>=.95*c["source_correct"] and c["verified_wrong"]==0,
                "mutations":sum(v for k,v in m["outcomes"].items() if not k.startswith("clean/") and not k.endswith("/first"))==720,
                "replay_revocation":True, "crashes":len(m["crashes"])==4,
                "repeat":m["trace_sha256"]==again["trace_sha256"] and m["controls"]==again["controls"]==3 and max(m["wall_s"],again["wall_s"])<=180}
    a.out.mkdir(parents=True,exist_ok=True);(a.out/"metrics.json").write_text(json.dumps(m,indent=2,sort_keys=True)+"\n");print(json.dumps(m))
if __name__=="__main__":main()
