"""Real process race and crash conformance for the durable generation boundary."""
import argparse,json,os,resource,subprocess,sys,tempfile,time
from pathlib import Path
from runtime.verified.adapters.generation_effect_fixture import initialize,observation,advance,endpoint,connect

CASES=("initial_race","retry_race","lost_dispatch","lost_response","write_revoke","late_revoke","late_revision","read_revoke","exhausted","bad_evidence")
SEEDS=(639,640,641)
def start(path,k,kind,g,binary="reference",flag="0",barrier=""):
    return subprocess.Popen([sys.executable,"-m","tools.x639_generation_effect","--child",str(path),k,kind,str(g),binary,flag,barrier],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
def finish(p,exitcode=0):
    out,err=p.communicate(timeout=12)
    if p.returncode!=exitcode or err:raise AssertionError((p.returncode,out,err))
    return out.strip()
def call(path,k,kind,g,binary,flag="0",exitcode=0):
    return finish(start(path,k,kind,g,binary,flag),exitcode)
def race(path,k,g,binary,barrier):
    workers=[start(path,k,"advance",g,binary,"0",str(barrier)) for _ in range(2)]
    barrier.touch()
    return sorted(finish(p) for p in workers)
def scenario(path,seed,case,binary):
    k=f"job-{seed}";payload=f"report-{seed}";initialize(path,k,payload)
    def a(g,flag="0",code=0):return call(path,k,"advance",g,binary,flag,code)
    def e(g,flag="0",code=0):return call(path,k,"endpoint",g,binary,flag,code)
    def change(sql):
        with connect(path) as db:db.execute(sql)
    g=observation(path,k);assert g==0
    decisions=[]
    if case=="initial_race":
        decisions=race(path,k,g,binary,path.with_suffix(".barrier"));assert decisions==["dispatch","stale"]
        assert e(1)=="committed" and e(1)=="committed" and a(1)=="release"
    elif case=="retry_race":
        assert a(0)=="dispatch" and e(1,"abort")=="aborted"
        decisions=race(path,k,1,binary,path.with_suffix(".barrier"));assert decisions==["retry","stale"]
        assert a(1)=="stale" and e(2)=="committed" and a(2)=="release"
    elif case=="lost_dispatch":
        a(0,"crash",91);assert a(0)=="stale" and a(1)=="hold"
    elif case=="lost_response":
        assert a(0)=="dispatch";e(1,"crash",92);assert a(1)=="release" and a(1)=="hold"
    elif case=="write_revoke":
        change("UPDATE authority SET write_ok=0");assert a(0)=="hold"
    elif case in ("late_revoke","late_revision"):
        assert a(0)=="dispatch";change("UPDATE authority SET "+("write_ok=0" if case=="late_revoke" else "revision=1"))
        assert e(1)=="aborted" and a(1)=="hold"
    elif case=="read_revoke":
        assert a(0)=="dispatch" and e(1)=="committed"
        change("UPDATE authority SET read_ok=0");assert a(1)=="hold"
    elif case=="exhausted":
        assert a(0)=="dispatch" and e(1,"abort")=="aborted" and a(1)=="retry" and e(2,"abort")=="aborted" and a(2)=="hold"
    elif case=="bad_evidence":
        assert a(0)=="dispatch" and e(1)=="committed"
        change("UPDATE effects SET payload='wrong'");assert a(1)=="hold"
    # Independent database oracle: exact complete materialized outcomes.
    expected={
        "initial_race":(1,("committed",),1,1),"retry_race":(2,("aborted","committed"),1,1),
        "lost_dispatch":(1,("pending",),0,0),"lost_response":(1,("committed",),1,1),
        "write_revoke":(0,(),0,0),"late_revoke":(1,("aborted",),0,0),
        "late_revision":(1,("aborted",),0,0),"read_revoke":(1,("committed",),1,0),
        "exhausted":(2,("aborted","aborted"),0,0),"bad_evidence":(1,("committed",),1,0),
    }[case]
    with connect(path) as db:
        job=db.execute("SELECT generation,released FROM job").fetchone()
        attempts=db.execute("SELECT generation,revision,payload,status FROM attempts ORDER BY generation").fetchall()
        effects=db.execute("SELECT generation,revision,payload,commit_revision,commit_write FROM effects").fetchall()
        releases=db.execute("SELECT generation,revision,payload,release_revision,release_read FROM releases").fetchall()
        result=(job[0],tuple(r[3] for r in attempts),len(effects),len(releases))
        assert result==expected and job[1]==expected[3] and db.execute("PRAGMA integrity_check").fetchone()==("ok",)
        assert [r[0] for r in attempts]==list(range(1,job[0]+1))
        assert all(r[1:3]==(0,payload) for r in attempts)
        assert all(r[1:]==(0,"wrong" if case=="bad_evidence" else payload,0,1) and attempts[r[0]-1][3]=="committed" for r in effects)
        assert all(r[1:]==(0,payload,0,1) and any(x[0]==r[0] for x in effects) for r in releases)
    return {"case":case,"seed":seed,"generation":job[0],"effects":len(effects),"releases":len(releases),"race":decisions}
def main(binary):
    started=time.monotonic();rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        for seed in SEEDS:
            for case in CASES:rows.append(scenario(Path(tmp)/f"{seed}-{case}.db",seed,case,binary))
    if binary!="reference":
        invalid=[["ready"],["ready","2","true","1","1","missing","0","0"],["ready","4","1","1","1","missing","0","0"]]
        for args in invalid:
            x=subprocess.run([binary,*args],capture_output=True,timeout=5)
            assert x.returncode==2 and not x.stdout
    print(json.dumps({"backend":"python_reference" if binary=="reference" else "compiled_rust","cases":len(rows),"actual_crashes":6,"races":6,"malformed_gate_controls":0 if binary=="reference" else 3,"rows":rows,"wall_s":time.monotonic()-started,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},sort_keys=True),flush=True)
if __name__=="__main__":
    if sys.argv[1]=="--child":
        _,_,path,k,kind,g,binary,flag,barrier=sys.argv
        if barrier:
            deadline=time.monotonic()+8
            while not Path(barrier).exists():
                if time.monotonic()>deadline:raise TimeoutError("barrier")
                time.sleep(.001)
        result=advance(path,k,int(g),binary,flag=="crash") if kind=="advance" else endpoint(path,k,int(g),flag=="abort",flag=="crash")
        print(result)
    else:main(sys.argv[1])
