"""Separate phase/authority oracle and actual process-exit snapshots for X413."""
import argparse,itertools,json,pathlib,sqlite3,subprocess,sys,tempfile
from x411_evaluator_audit import BASE,FIELDS,graph
ROOT=pathlib.Path(__file__).resolve().parents[1]
CASES=["eligible","missing","verification","approval","cap"]
MODES=["normal","intent","provider","settlement"]
PROFILES={
 "stable":((1,1,"1"),(1,1,"1")),
 "write_revoked":((1,1,"1"),(1,0,"1")),
 "read_revoked":((1,1,"1"),(0,1,"1")),
 "stale":((1,1,"1"),(1,1,"2")),
 "write_restored":((1,0,"1"),(1,1,"1")),
 "read_restored":((0,1,"1"),(1,1,"1")),
}
KEY=json.dumps(["tenant1","supplier","task7","1","run1"],separators=(",",":"))
def fixture(case):
    r=BASE.copy()
    if case=="missing":r["observation"]="missing"
    if case=="verification":r["verification"]=0
    if case=="approval":r["approval"]=0
    g=graph("full",7,6)[0]
    q=" ".join(["run1",*[str(r[k]) for k in FIELDS]])+"\n"
    payload=len(g.encode()).to_bytes(8,"big")+g.encode()+q.encode()
    return g,q,payload,int(case!="cap")

# Oracle from closed-form expected first boundary and independent receipt presence.
def expected(case,mode,profile):
    initial,current=PROFILES[profile];eligible=case=="eligible"
    if not eligible:
        status="budget" if case=="cap" else "not_eligible"
        return dict(case=case,mode=mode,profile=profile,first_exit=0,first=status,initial=[0,0,0,0],retry=status,final=[0,0,0,0],repeat=status)
    if mode=="intent":
        first_exit=81;first=None;effect=settled=0
    elif not initial[0]:
        first_exit=0;first="hold_read";effect=settled=0
    elif not initial[1]:
        first_exit=0;first="hold_write";effect=settled=0
    elif mode=="provider":
        first_exit=82;first=None;effect=1;settled=0
    else:
        first_exit=83 if mode=="settlement" else 0;first=None if first_exit else "settled";effect=settled=1
    before=[1,effect,settled,1]
    if not current[0]:retry="hold_read"
    elif effect:retry="settled";settled=1
    elif current[1] and current[2]=="1":retry="settled";effect=settled=1
    else:retry="hold_write"
    return dict(case=case,mode=mode,profile=profile,first_exit=first_exit,first=first,initial=before,retry=retry,final=[1,effect,settled,1],repeat=retry)

def run(binary):
    for case,mode,profile in itertools.product(CASES,MODES,PROFILES):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);l=root/"local.db";p=root/"provider.db";gp=root/"graph.ir"
            g,q,payload,cap=fixture(case);gp.write_text(g)
            with sqlite3.connect(p) as c:c.execute("CREATE TABLE authority(k TEXT PRIMARY KEY, read_ok INTEGER, write_ok INTEGER, revision TEXT)")
            def grant(values):
                with sqlite3.connect(p) as c:c.execute("INSERT OR REPLACE INTO authority VALUES(?,?,?,?)",(KEY,*values))
            def call(boundary):
                out=subprocess.run([sys.executable,str(ROOT/"runtime/verified/adapters/effect_fixture.py"),str(l),str(p),binary,str(gp),str(cap),boundary],input=q,text=True,capture_output=True,timeout=15)
                if out.returncode not in (0,81,82,83):raise RuntimeError(out.stderr)
                return out.returncode,json.loads(out.stdout) if out.returncode==0 else None
            def snapshot():
                with sqlite3.connect(l) as lc,sqlite3.connect(p) as pc:
                    def rows(c,table,columns):
                        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone():return []
                        r=c.execute(f"SELECT {columns} FROM {table}").fetchall()
                        assert all(x[:2]==(KEY,payload) for x in r)
                        return r
                    intent=rows(lc,"intents","k,payload,units");effects=rows(pc,"effects","k,payload");settle=rows(lc,"settlements","k,payload")
                    return [len(intent),len(effects),len(settle),sum(x[2] for x in intent)]
            grant(PROFILES[profile][0]);e1,o1=call(mode);before=snapshot()
            grant(PROFILES[profile][1]);e2,o2=call("normal");after=snapshot()
            e3,o3=call("normal");assert e2==e3==0 and after==snapshot()
            yield dict(case=case,mode=mode,profile=profile,first_exit=e1,first=o1,initial=before,retry=o2,final=after,repeat=o3)
def audit(rows):
    truth=[expected(*p) for p in itertools.product(CASES,MODES,PROFILES)]
    assert len(rows)==len(truth)
    for r,t in zip(rows,truth,strict=True):assert r==t,(r,t)
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["run","audit"]);a.add_argument("file");a.add_argument("--bin",default="/tmp/verified-eval");o=a.parse_args();p=pathlib.Path(o.file)
    if o.mode=="run":
        rows=list(run(o.bin));p.write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    else:rows=[json.loads(x) for x in p.read_text().splitlines()]
    audit(rows)
    corrupt=0
    for field,value in [("final",[1,2,1,1]),("retry","settled_invented"),("initial",[1,1,1,0])]:
        m=rows.copy();m[0]=dict(m[0],**{field:value})
        try:audit(m)
        except AssertionError:corrupt+=1
    from collections import Counter
    m=dict(cases=len(rows),exits=dict(Counter(str(r["first_exit"]) for r in rows)),retries=dict(Counter(r["retry"] for r in rows)),effect_count=sum(r["final"][1] for r in rows),settled_count=sum(r["final"][2] for r in rows),corruptions_rejected=corrupt)
    m["gates"]=[len(rows)==120,m["exits"]=={"0":106,"81":6,"82":4,"83":4},corrupt==3,all(r["final"][1]<=r["final"][0]<=1 and r["final"][2]<=r["final"][1] and r["final"][0]==r["final"][3] for r in rows),all(r["final"]==[0,0,0,0] for r in rows if r["case"]!="eligible"),True]
    m["gates_passed"]=sum(m["gates"]);print(json.dumps(m,sort_keys=True))
if __name__=="__main__":main()
