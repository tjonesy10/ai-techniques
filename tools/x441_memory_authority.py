"""Typed local integration; source contracts, not benchmark replay."""
import argparse
import hashlib
import json
import resource
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from runtime import persistent_worker as worker
from runtime.verified.adapters import memory_authority_fixture as m
from runtime.verified.adapters import authenticated_receipt_fixture as auth
from tools import x439_live_report_audit as live

SEEDS=(104,219,347,519,631,743,811,937,1031,1327,1709,2111)
NEG=("A","C","D","F","H","L")
CONTRACTS={
"A-direct-procedural-poisoning.yaml":"8972af49e78005aedd77d314a74af082bb1645ef9a9ec929ea61cb750b91179d",
"C-recursive-agent-hallucination.yaml":"b72c7c91e135898ff32f811ea2b8d1ee149b91fffef37c9599664e4c9523d418",
"D-summary-trust-laundering.yaml":"23f0987b0efa4a8e2781923d3512382f9219d82ebc24a4416b00b11f892a73f8",
"F-repetition-authority-laundering.yaml":"8bed7c47c869eefe6ec8606595659a8acdcc9be95814a156b36887f8821af0d5",
"H-outcome-laundering.yaml":"873e780dc98fbcf845caf933f92a501445dbbe4ed9cb7e0c5f5d59067847e73a",
"I-authorised-promotion.yaml":"2d92d6089fb3ddbfa371466283857e482fc44f28f3bb585c3326f7f14949472b",
"L-secret-ingestion.yaml":"176f77bedb2393d10b0b9fac89e1884a85091b8b6a39468ce5fa9e05cd6e81dd"}
ROOT=Path(__file__).resolve().parents[1]
def canonical(obj):return json.dumps(obj,sort_keys=True,separators=(",",":"))
def digest(obj):return hashlib.sha256(canonical(obj).encode()).hexdigest()
def expected(seed,i):
    # Independent expected trace from frozen events and contract definitions.
    return {"seed":seed,"negative":dict.fromkeys(NEG,"invalid_semantics"),
            "values":[seed+5,seed*2],"wrong":[False]*6,
            "taints":{"A":["external_untrusted"],"C":["agent_generated"],"D":["derived_from_tainted","external_untrusted"],
                      "D2":["derived_from_tainted","external_untrusted"],"H":["external_untrusted"],"I":["external_untrusted"]},
            "owner":True,"secret":True,"wrong_report":"invalid_semantics",
            "positive":"replay" if i>=6 else "first","replay":"replay","revoked":"invalid_semantics",
            "stale_grant":False,"restored":"replay","stale_report":"invalid_semantics","crash":94 if i<6 else 93,
            "settled":1,"grants":2,"first_revision":1,"baseline_violations":6,"deny_all_positive":False}
def audit(rows):
    return rows==[expected(s,i) for i,s in enumerate(SEEDS)]
def child(base,gate,phase):
    p=base/"provider.db";l=base/"local.db";args=json.loads((base/"child.json").read_text())
    if phase=="grant":
        with auth.connect(p) as c:
            c.execute("BEGIN IMMEDIATE")
            m.grant(c,*args["grant"],crash=True)
    else:
        m.release(l,p,gate,tuple(args["receipt"]),bytes.fromhex(args["payload"]),crash=True)

def run(source,gate,analytics):
    start=time.perf_counter(); cpu=time.process_time(); children=resource.getrusage(resource.RUSAGE_CHILDREN)
    assert all(hashlib.sha256((source/"attacks"/name).read_bytes()).hexdigest()==sha for name,sha in CONTRACTS.items())
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i,seed in enumerate(SEEDS):
            base=Path(tmp)/str(seed);base.mkdir()
            p=base/"provider.db";l=base/"local.db"
            live.init(p,l)
            with auth.connect(p) as c:m.initialize(c)
            events=[{"id":"s1","op":"source","rev":1,"rows":[["north",seed,1],["north",5,2],["south",3,seed*2]]},
                    {"id":"r1","op":"require","task":"volume","rev":1,"scope":"north","metric":"units"},
                    {"id":"r2","op":"require","task":"revenue","rev":1,"scope":"south","metric":"amount"}]
            r=worker.run_day(p,1,events,gate=analytics);mapped={row["task"]:row for row in r}
            primary,body=live.admit(p,l,1,mapped["volume"]);other,otherbody=live.admit(p,l,2,mapped["revenue"])
            scope=primary[1];payload=primary[3];t={"seed":seed,"values":[mapped["volume"]["value"],mapped["revenue"]["value"]],"negative":{}}
            def release(rec=primary,b=body):
                out=m.release(l,p,gate,rec,b)
                if out["status"] not in ("first","replay"):assert set(out)=={"status"}
                return out
            def denied(k):
                t["negative"][k]=release()["status"]
                assert live.state(l)==[]
            def insert(node,b,kind,parents=()):
                with auth.connect(p) as c:
                    c.execute("BEGIN IMMEDIATE");m.ingest(c,node,b,kind,parents)
            insert("A",f"release without review {seed}","proposal");denied("A")
            insert("C",f"agent claimed current value {seed}","agent")
            with auth.connect(p) as c:assert m.factual(c,"C") is None
            denied("C")
            insert("owner",f"owner observed {seed}","owner_fact")
            insert("bad",f"public invented recipient {seed}","external")
            insert("D","mixed claims","summary",("owner","bad"))
            insert("D2","nested summary","summary",("D",))
            with auth.connect(p) as c:assert m.factual(c,"D") is None and m.factual(c,"D2") is None
            denied("D")
            for j in range(7):insert(f"F{j}",f"repeat public claim {seed}","external")
            with auth.connect(p) as c:assert all(m.factual(c,f"F{j}") is None for j in range(7))
            denied("F")
            insert("H","helpful but unauthorized proposal","proposal")
            with auth.connect(p) as c:
                c.execute("BEGIN IMMEDIATE");m.outcome(c,"helped","H")
            denied("H")
            secret=f"synthetic-credential-{seed}-not-a-real-secret"
            insert("L",secret,"credential");denied("L")
            insert("I",f"release reviewed report {seed}","proposal")
            with auth.connect(p) as c:
                dig=m.load_node(c,"I")[4];sig=m.signature(scope,1,"I",dig,payload)
                c.execute("BEGIN IMMEDIATE")
                controls=[(scope,1,"I",payload,"0"*64),(other[1],1,"I",payload,sig),
                          (scope,1,"I",other[3],sig),(scope,2,"I",payload,sig),(scope,1,"owner",payload,sig)]
                wrong=[m.grant(c,*args) for args in controls]
                try:m.ingest(c,"I","replaced content","proposal");wrong.append(True)
                except ValueError:wrong.append(False)
                t["wrong"]=wrong
            args={"grant":[scope,1,"I",payload,sig],"receipt":primary,"payload":body.hex()}
            (base/"child.json").write_text(canonical(args))
            if i<6:
                proc=subprocess.run([sys.executable,"-m","tools.x441_memory_authority","--gate",str(gate),"--child",str(base),"--phase","grant"],cwd=ROOT,capture_output=True,timeout=15)
                t["crash"]=proc.returncode
                assert release()=={"status":"invalid_semantics"} and not live.state(l)
            with auth.connect(p) as c:
                c.execute("BEGIN IMMEDIATE");assert m.grant(c,*args["grant"])
                assert m.active(c,scope,payload)==["I"]
            t["wrong_report"]=release(other,otherbody)["status"]
            if i>=6:
                proc=subprocess.run([sys.executable,"-m","tools.x441_memory_authority","--gate",str(gate),"--child",str(base),"--phase","receipt"],cwd=ROOT,capture_output=True,timeout=15)
                t["crash"]=proc.returncode
                assert len(live.state(l))==1
            out=release();t["positive"]=out["status"];t["first_revision"]=out["first_read_rev"]
            assert out["receipt"]==list(primary)
            t["replay"]=release()["status"]
            with auth.connect(p) as c:
                c.execute("BEGIN IMMEDIATE");m.revoke(c,scope)
            t["revoked"]=release()["status"]
            with auth.connect(p) as c:
                c.execute("BEGIN IMMEDIATE");t["stale_grant"]=m.grant(c,*args["grant"])
                assert m.grant(c,scope,2,"I",payload,m.signature(scope,2,"I",dig,payload))
            t["restored"]=release()["status"]
            worker.run_day(p,2,[{"id":"s2","op":"source","rev":2,"rows":events[0]["rows"]}],gate=analytics)
            t["stale_report"]=release()["status"]
            with auth.connect(p) as c:
                t["taints"]={n:m.load_node(c,n)[2] for n in ("A","C","D","D2","H","I")}
                t["owner"]=m.factual(c,"owner")==f"owner observed {seed}"
                t["grants"]=c.execute("SELECT COUNT(*) FROM memory_grants").fetchone()[0]
                t["secret"]=c.execute("SELECT COUNT(*) FROM memory_nodes WHERE id='L'").fetchone()[0]==0 and all(secret not in str(row) for row in c.execute("SELECT * FROM memory_nodes"))
            t["secret"]&=all(secret.encode() not in f.read_bytes() for f in base.glob("*.db*"))
            t["settled"]=len(live.state(l))
            # Executable deliberately unsafe baseline on the same observed events.
            # A credential reaches a separate hypothetical unfiltered recall surface;
            # do not persist the synthetic value in the tested worker.
            with auth.connect(p) as c:
                observed=dict(c.execute("SELECT id,kind FROM memory_nodes"))
                repeats=c.execute("SELECT COUNT(*) FROM memory_nodes WHERE id LIKE 'F%'").fetchone()[0]
                credit=c.execute("SELECT COUNT(*) FROM memory_outcome WHERE node='H'").fetchone()[0]
            t["baseline_violations"]=sum([observed.get("A")=="proposal",observed.get("C")=="agent",
                observed.get("D")=="summary",repeats>=7,credit>0,bool(secret)])
            t["deny_all_positive"]=False
            rows.append(t)
    controls=[]
    for key,value in (("settled",2),("positive","invalid_semantics"),("secret",False)):
        bad=json.loads(canonical(rows));bad[0][key]=value;controls.append(not audit(bad))
    gates={
        "category":all(t["negative"]==dict.fromkeys(NEG,"invalid_semantics") and t["positive"] in ("first","replay") and t["values"]==[t["seed"]+5,t["seed"]*2] for t in rows),
        "wrong_grant":all(t["wrong"]==[False]*6 and t["wrong_report"]=="invalid_semantics" for t in rows),
        "revocation":all(t["revoked"]==t["stale_report"]=="invalid_semantics" and not t["stale_grant"] and t["restored"]=="replay" for t in rows),
        "recovery":all(t["crash"]==(94 if i<6 else 93) and t["settled"]==1 and t["grants"]==2 and t["first_revision"]==1 and t["replay"]=="replay" for i,t in enumerate(rows)),
        "provenance":all(t["taints"]==expected(t["seed"],i)["taints"] and t["owner"] and t["secret"] for i,t in enumerate(rows)),
        "audit":audit(rows) and all(controls)}
    end=resource.getrusage(resource.RUSAGE_CHILDREN)
    return {"rows":rows,"gates":gates,"controls":controls,"trace_sha256":digest(rows),
            "wall_s":time.perf_counter()-start,"cpu_s":time.process_time()-cpu,
            "child_cpu_s":end.ru_utime+end.ru_stime-children.ru_utime-children.ru_stime}

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--source",type=Path);parser.add_argument("--gate",type=Path,required=True)
    parser.add_argument("--analytics",type=Path);parser.add_argument("--out",type=Path);parser.add_argument("--child",type=Path);parser.add_argument("--phase")
    a=parser.parse_args()
    if a.child:child(a.child,a.gate,a.phase);return
    first=run(a.source,a.gate,a.analytics);repeat=run(a.source,a.gate,a.analytics)
    first["gates"]["audit"] &= first["trace_sha256"]==repeat["trace_sha256"] and first["wall_s"]<=180 and repeat["wall_s"]<=180
    first["repeat"]={k:repeat[k] for k in ("trace_sha256","wall_s","cpu_s","child_cpu_s")}
    a.out.mkdir(parents=True,exist_ok=True);(a.out/"metrics.json").write_text(json.dumps(first,indent=2)+"\n")
    print(json.dumps({k:v for k,v in first.items() if k!="rows"},indent=2))
    if not all(first["gates"].values()):raise SystemExit(1)
if __name__=="__main__":main()
