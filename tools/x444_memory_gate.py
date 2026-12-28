"""Frozen finite Rust/Lean correspondence and local fixture integration.

No new authority, data transmission, paid calls, or real effects.
"""
import argparse
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
import resource
import subprocess
import tempfile
import time

from runtime.verified.adapters import authenticated_receipt_fixture as auth
from runtime.verified.adapters import live_report_fixture as live
from runtime.verified.adapters import memory_authority_fixture as m
from runtime.verified.adapters import memory_gate_fixture as mg
from runtime import persistent_worker as worker

ROOT = Path(__file__).resolve().parents[1]
KINDS = ("external","agent","owner_fact","proposal","summary","credential")
SEEDS = (23,37,61,83)
SOURCE = ROOT/"runtime/verified/src/memory.rs"
BIN = ROOT/"runtime/verified/src/bin/memory_gate.rs"
LIB = ROOT/"runtime/verified/src/lib.rs"
MUTATIONS = {
    "proposal":("kind == Kind::Proposal\n        &&","true\n        &&"),
    "nonzero_epoch":("&& current.epoch != 0","&& true"),
    "authentication":("&& authenticated","&& true"),
    "scope":("&& current.scope == grant.scope","&& true"),
    "epoch":("&& current.epoch == grant.epoch","&& true"),
    "node":("&& current.node == grant.node","&& true"),
    "digest":("&& current.digest == grant.digest","&& true"),
    "payload":("&& current.payload == grant.payload","&& true"),
    "read":("&& read_current","&& true"),
    "semantic":("&& semantic_current","&& true"),
    "external_union":("external: self.external || other.external","external: self.external"),
    "agent_union":("agent: self.agent || other.agent","agent: self.agent"),
    "derived_union":("derived: self.derived || other.derived","derived: self.derived"),
    "summary_mark":("t.derived |= t.external || t.agent","t.derived |= false"),
    "factual_kind":("kind == Kind::OwnerFact && taint == Taint::default()","taint == Taint::default()"),
    "credential":("kind == Kind::Credential || ","false || "),
}
COMBINED = (("authentication","scope"),("read","semantic"),("external_union","summary_mark"))
def hash_num(n):return f"{n:064x}"
def cases():
    rows=[];expected=[]
    for kind in KINDS:
        for mask in range(512):
            v=lambda i:2 if mask&(1<<i) else 1
            c=(1,0 if mask&1 else 1,hash_num(1),hash_num(1),hash_num(1))
            g=(v(1),v(2),hash_num(v(3)),hash_num(v(4)),hash_num(v(5)))
            checks=tuple(int(not mask&(1<<i)) for i in (6,7,8))
            rows.append("\t".join(map(str,("G",kind,*c,*g,*checks))))
            # Independent finite truth table: one admissible valuation.
            expected.append("allow" if kind=="proposal" and mask==0 else "hold")
        def append(parents):
            rows.append("\t".join(map(str,("T",kind,*parents))))
            if kind=="credential" or (bool(parents) != (kind=="summary")):
                expected.append("discard");return
            flags=set()
            for t in parents:
                flags.update(j for j in range(3) if t//(2**j)%2)
            if kind in {"external","proposal"}:flags.add(0)
            if kind=="agent":flags.add(1)
            if kind=="summary" and flags:flags.add(2)
            expected.append(f"{sum(2**j for j in flags)}:{int(kind=='owner_fact' and not flags)}")
        append(())
        for i in range(8):
            append((i,))
            for j in range(8):
                append((i,j))
                for h in range(8):append((i,j,h))
    # Distinguish zero-current epoch from merely unequal epochs. In the main
    # matrix zero epoch always differs from the supplied positive grant.
    for kind in KINDS:
        rows.append("\t".join(map(str,("G",kind,1,0,*([hash_num(1)]*3),1,0,*([hash_num(1)]*3),1,1,1))))
        expected.append("hold")
    return rows,expected

def run_gate(path,rows):
    r=subprocess.run([str(path)],input="\n".join(rows)+"\n",capture_output=True,text=True,timeout=30,check=True)
    return r.stdout.splitlines()

def compile_mutant(rust,folder,names):
    text=SOURCE.read_text()
    for name in names:
        old,new=MUTATIONS[name]
        assert text.count(old)==1,name
        text=text.replace(old,new)
    # Compiles private modified source as a test-only crate.
    p=folder/"mutant.rs"
    p.write_text("pub mod memory;\n")
    (folder/"memory.rs").write_text(text)
    rlib=folder/"libverified_ir.rlib"
    exe=folder/"mutant"
    subprocess.run([str(rust),"--edition=2024","--crate-name","verified_ir","--crate-type","rlib","-O",str(p),"-o",str(rlib)],check=True,capture_output=True,timeout=30)
    subprocess.run([str(rust),"--edition=2024","-O",str(BIN),"--extern",f"verified_ir={rlib}","-o",str(exe)],check=True,capture_output=True,timeout=30)
    return exe

def fixture(receipt_gate,memory_gate,analytics):
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        for seed in SEEDS:
            base=Path(tmp)/str(seed);base.mkdir();p=base/"p.db";l=base/"l.db"
            live.init(p,l)
            with auth.connect(p) as c:m.initialize(c)
            source=[["north",seed,1],["north",5,2],["south",3,seed*2]]
            reports=worker.run_day(p,1,[{"id":"s1","op":"source","rev":1,"rows":source},
                {"id":"r1","op":"require","task":"volume","rev":1,"scope":"north","metric":"units"},
                {"id":"r2","op":"require","task":"revenue","rev":1,"scope":"south","metric":"amount"}],gate=analytics)
            r={x["task"]:x for x in reports}
            receipt,payload=live.admit(p,l,1,r["volume"]);other,otherpayload=live.admit(p,l,2,r["revenue"])
            target=receipt[3];scope=receipt[1]
            out=[]
            def rel(rec=receipt,body=payload):
                result=mg.release(l,p,receipt_gate,memory_gate,rec,body)
                out.append(result["status"])
                if result["status"] not in ("first","replay"):
                    assert set(result)=={"status"}
            rel() # absent grant
            with auth.connect(p) as c:
                c.execute("BEGIN IMMEDIATE")
                m.ingest(c,"owner","observed","owner_fact")
                m.ingest(c,"proposal","candidate report","proposal")
                m.ingest(c,"external","untrusted","external")
                m.ingest(c,"summary","summary",("external","owner"))
                m.outcome(c,"helpful","proposal")
                for node in ("owner","summary"):
                    dig=m.load_node(c,node)[4]
                    # Explicitly corrupt fixture storage with signed wrong-kind
                    # rows; normal grant() would reject these.
                    c.execute("INSERT INTO memory_grants VALUES(?,?,?,?,?)",(scope,1,node,target,m.signature(scope,1,node,dig,target)))
                dig=m.load_node(c,"proposal")[4]
                # Wrong HMAC for exact current proposal; positive grant uses a
                # different node to keep invalid history immutable.
                c.execute("INSERT INTO memory_grants VALUES(?,?,?,?,?)",(scope,1,"proposal",target,"0"*64))
            rel() # owner/summary/credit/forgery cannot authorize
            with auth.connect(p) as c:
                c.execute("BEGIN IMMEDIATE")
                m.ingest(c,"approved","reviewed report","proposal")
                dig=m.load_node(c,"approved")[4]
                assert m.grant(c,scope,1,"approved",target,m.signature(scope,1,"approved",dig,target))
            rel();rel();rel(other,otherpayload)
            auth.change_policy(p,2,"denied")
            rel()
            auth.change_policy(p,3,"allowed")
            with auth.connect(p) as c:
                c.execute("BEGIN IMMEDIATE");m.revoke(c,scope)
            rel() # old owner approval
            with auth.connect(p) as c:
                c.execute("BEGIN IMMEDIATE");assert m.grant(c,scope,2,"approved",target,m.signature(scope,2,"approved",dig,target))
            rel()
            worker.run_day(p,2,[{"id":"s2","op":"source","rev":2,"rows":source}],gate=analytics)
            rel() # numerically identical, obsolete requirements/source binding
            with auth.connect(p) as c:
                taint=m.load_node(c,"summary")[2]
                grants=c.execute("SELECT COUNT(*) FROM memory_grants").fetchone()[0]
            results.append(dict(seed=seed,value=r["volume"]["value"],other=r["revenue"]["value"],statuses=out,settled=len(live.state(l)),taint=taint,grants=grants))
    return results
def expected_fixture(rows):
    return all(x=={"seed":s,"value":s+5,"other":2*s,
        "statuses":["invalid_semantics","invalid_semantics","first","replay","invalid_semantics","hold_read","invalid_semantics","replay","invalid_semantics"],
        "settled":1,"taint":["derived_from_tainted","external_untrusted"],"grants":5} for s,x in zip(SEEDS,rows)) and len(rows)==len(SEEDS)

def run(a):
    stamp=time.perf_counter();cpu=time.process_time()
    rows,expected=cases()
    actual=run_gate(a.memory_gate,rows)
    proof=a.proof.read_text()
    axioms=[line for line in proof.splitlines() if "depends on axioms:" in line or "does not depend on any axioms" in line]
    lean=a.lean.read_text().splitlines()
    malformed=[rows[0].replace("external","unknown"),rows[0]+"\textra",rows[0].replace(hash_num(1),"G"*64,1),rows[0].replace("\t1\t","\t01\t",1),"T\tsummary\t8","T\tsummary\t0\t1\t2\t3","T\towner_fact\t-1","G\tproposal\t1"]
    errors=[]
    for row in malformed:
        r=subprocess.run([str(a.memory_gate)],input=row+"\n",capture_output=True,text=True,timeout=5)
        errors.append(r.returncode!=0 and r.stdout=="")
    counts={}
    with tempfile.TemporaryDirectory() as d:
        for names in [(n,) for n in MUTATIONS]+list(COMBINED):
            altered=run_gate(compile_mutant(a.rust,Path(d),names),rows)
            counts["+".join(names)]=sum(x!=y for x,y in zip(altered,expected)) if len(altered)==len(expected) else -1
    first=fixture(a.receipt_gate,a.memory_gate,a.analytics);second=fixture(a.receipt_gate,a.memory_gate,a.analytics)
    wrong=json.loads(json.dumps(first));wrong[0]["statuses"][1]="first"
    bad=[list(actual),actual[:-1],actual[1:]+actual[:1]]
    bad[0][0]="allow" if actual[0]=="hold" else "hold"
    controls=[x!=expected for x in bad]+[not expected_fixture(wrong)]
    gates={
        "proof":len(axioms)==10 and "sorryAx" not in proof and "error:" not in proof,
        "finite":actual==expected==lean,
        "mutation":len(counts)==19 and min(counts.values())>0,
        "malformed":all(errors) and len(errors)==8,
        "fixture":expected_fixture(first) and first==second,
        "audit":all(controls),
    }
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(cases=len(rows),decisions=dict(Counter(actual)),proofs=axioms,mutation_mismatches=counts,
        malformed=errors,controls=controls,gates=gates,fixture=first,
        output_sha256=hashlib.sha256(("\n".join(actual)+"\n").encode()).hexdigest(),
        elapsed_s=time.perf_counter()-stamp,parent_cpu_s=time.process_time()-cpu,child_cpu_s=r.ru_utime+r.ru_stime,child_peak_rss_kib=r.ru_maxrss)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("memory-gate","receipt-gate","analytics","rust","lean","proof","out"):p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args();result=run(a);a.out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="fixture"},indent=2))
