"""X652 admission carried through existing compiled policy and durable fixture."""
import hashlib,json,select,sqlite3,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
from contextlib import closing
from tools.x652_independent_anchor import PINS,sha,rows,canon,change,independent
from tools.x642_split_release import BASE,observe
from runtime.verified.adapters import spdx_source_fixture as a,generation_effect_fixture as gen,workflow_generation_fixture as wf,split_generation_release_fixture as split

BASE_MODES=("intact","pre-selected","pre-unrelated","pre-reformat")
EXTRA=("post-source","revoked","projection","bypass","crash_before","crash_after","race")
def scenario(folder,raw,version,q,anchored,mode,evaluator,gate):
    s,l,p=(folder/n for n in ("s.db","l.db","p.db"))
    catalog=rows(raw,version);original=catalog[q]
    other=next(k for k in sorted(catalog) if k!=q)
    altered=change(raw,other)
    admitted={"pre-selected":lambda:change(raw,q),"pre-unrelated":lambda:altered,"pre-reformat":lambda:canon(json.loads(raw))}.get(mode,lambda:raw)()
    pin=a.pin_for(admitted,version,anchored); checked=a.material(admitted,version,q,pin)
    result=dict(version=version,query=q,anchored=anchored,mode=mode,exits=0,contention=False,replay=None,equal=rows(admitted,version)[q]==original)
    if checked is None:
        assert anchored and mode.startswith("pre-") and not any(x.exists() for x in (s,l,p))
        return dict(result,out="admission-hold",published=False)
    identity,proposal=checked
    with closing(sqlite3.connect(":memory:")) as db:
        assert independent(db,raw,q)==original and independent(db,admitted,q)==proposal
    req=a.request(identity)
    k=wf.provision(p,evaluator,BASE,req,2,True,True)
    split.provision(l,p,k);a.provision(s,l,k,admitted,identity)
    assert wf.admit(p,k,evaluator,BASE,req,2)=="admitted"
    assert gen.advance(p,k,0,gate)=="dispatch" and gen.endpoint(p,k,1)=="committed"
    evidence=observe(p,k,1)
    if mode=="post-source":a.replace(s,altered)
    elif mode=="revoked":
        with closing(gen.connect(p)) as db:db.execute("UPDATE authority SET read_ok=0")
    elif mode=="projection":proposal=[proposal[0]+" [wrong]",proposal[1]]
    def publish():return a.publish(s,l,p,k,gate,evidence,version,q,pin,proposal)
    def child(crash):
        return subprocess.Popen([sys.executable,"-m","tools.x653_durable_source_anchor","--child",str(s),str(l),str(p),k,gate,version,q,pin,json.dumps(proposal),crash],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    if mode=="bypass":out=split.publish(l,p,k,1,gate,evidence)
    elif mode in ("crash_before","crash_after"):
        before=mode=="crash_before"
        c=child("before" if before else "after");o,e=c.communicate(timeout=15)
        assert (c.returncode,o,e)==(94 if before else 95,"","")
        with closing(gen.connect(l)) as db:
            for table in ("published","claim_source_receipt"):assert db.execute(f"SELECT count(*) FROM {table}").fetchone()==(0 if before else 1,)
        out=publish();assert out==("first" if before else "replay")
        result["exits"]=1
    elif mode=="race":
        proc=child("race")
        try:
            assert select.select([proc.stdout],[],[],10)[0] and proc.stdout.readline().strip()=="locked"
            try:a.replace(s,altered,timeout=0)
            except sqlite3.OperationalError as e:assert e.sqlite_errorcode==sqlite3.SQLITE_BUSY;result["contention"]=True
            assert result["contention"]
            o,e=proc.communicate("continue\n",timeout=15)
            assert (proc.returncode,o.strip(),e)==(0,"first","");out=o.strip()
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()
        a.replace(s,altered);result["replay"]=publish();assert result["replay"]=="hold_source"
    else:out=publish()
    success=mode in BASE_MODES+("crash_before","crash_after","race")
    expected="replay" if mode=="crash_after" else "first" if success else "hold" if mode=="revoked" else "hold_source"
    assert out==expected,(mode,out,expected)
    if success and mode!="race":
        result["replay"]=publish();assert result["replay"]=="replay"
    with closing(gen.connect(l)) as db,closing(gen.connect(p)) as provider,closing(gen.connect(s)) as src:
        assert db.execute("SELECT count(*) FROM published").fetchone()==(int(success),)
        assert db.execute("SELECT k,intent,generation,source_digest FROM claim_source_receipt").fetchall()==([(k,identity,1,pin)] if success else [])
        assert provider.execute("SELECT count(*) FROM releases").fetchone()==(0,)
        for conn in (db,provider,src):
            assert conn.execute("PRAGMA integrity_check").fetchone()==("ok",)
            assert conn.execute("PRAGMA foreign_key_check").fetchall()==[]
    return dict(result,out=out,published=success)
def main(evaluator,gate,root):
    start=time.monotonic();records=[]
    with tempfile.TemporaryDirectory() as tmp:
        for version,(commit,blob,size,digest,n) in PINS.items():
            raw=(Path(root)/(version+".json")).read_bytes()
            assert len(raw)==size and sha(raw)==digest and hashlib.sha1(b"blob "+str(size).encode()+b"\0"+raw).hexdigest()==blob
            catalog=rows(raw,version);assert len(catalog)==n
            for q in sorted(catalog)[:2]:
                for anchor,modes in ((False,BASE_MODES),(True,BASE_MODES+EXTRA)):
                    for mode in modes:
                        folder=Path(tmp)/str(len(records));folder.mkdir()
                        records.append(scenario(folder,raw,version,q,anchor,mode,evaluator,gate))
    self_rows=[r for r in records if not r["anchored"]];bound=[r for r in records if r["anchored"]]
    assert len(records)==90 and len(self_rows)==24 and len(bound)==66
    assert sum(r["published"] for r in self_rows)==sum(r["published"] for r in bound)==24
    assert sum(r["out"]=="admission-hold" for r in bound)==18
    assert sum(r["exits"] for r in bound)==12 and sum(r["contention"] for r in bound)==6
    assert sum(r["replay"]=="hold_source" for r in bound)==6
    assert sum(r["equal"] for r in self_rows if r["mode"].startswith("pre-"))==12
    print(json.dumps(dict(backend="actual_compiled_rust",cases=len(records),rows=records,wall_s=time.monotonic()-start),sort_keys=True),flush=True)
if __name__=="__main__":
    if sys.argv[1]=="--child":
        _,_,s,l,p,k,gate,v,q,pin,proposal,mode=sys.argv
        def locked():
            print("locked",flush=True);assert input()=="continue"
        print(a.publish(s,l,p,k,gate,observe(p,k,1),v,q,pin,json.loads(proposal),mode if mode!="race" else "",locked=locked if mode=="race" else None),flush=True)
    elif sys.argv[1]=="--fetch":
        root=Path(sys.argv[2]);root.mkdir(parents=True,exist_ok=True)
        for v,(commit,_,size,digest,_) in PINS.items():
            url=f"https://raw.githubusercontent.com/spdx/license-list-data/{commit}/json/licenses.json"
            raw=urllib.request.urlopen(url,timeout=30).read()
            assert len(raw)==size and sha(raw)==digest
            (root/(v+".json")).write_bytes(raw)
    else:main(*sys.argv[1:])
