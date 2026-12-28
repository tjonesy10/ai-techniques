"""Actual overlapping SQLite writers and independent set-based outcome oracle."""
import argparse,itertools,json,multiprocessing as mp,pathlib,sqlite3,sys,tempfile
from x411_evaluator_audit import BASE,FIELDS,graph
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runtime/verified/adapters"))
from effect_fixture import advance,connect,PROVIDER
CAPS=(0,1,2)
PATTERNS=("same","run","scope")
MODES=("normal","intent","provider","settlement")
def fixture(pattern,worker):
    r=BASE.copy();g=graph("full",7,6)[0];run="run1"
    if worker=="B":
        if pattern=="run":run="run2"
        if pattern=="scope":
            r["scope"]="other";g=g.replace("tenant1 supplier task7","tenant1 other task7")
    q=(" ".join([run,*[str(r[k]) for k in FIELDS]])+"\n").encode()
    g=g.encode();k=json.dumps([r["tenant"],r["scope"],r["task"],str(r["revision"]),run],separators=(",",":"))
    return k,g,q,len(g).to_bytes(8,"big")+g+q
def worker(l,p,binary,g,q,cap,mode,pipe,hold):
    def hook(stage):
        pipe.send(stage)
        if stage=="ready" or (stage=="acquired" and hold):assert pipe.recv()=="go"
    pipe.send(advance(l,p,binary,g,q,cap,mode,hook))
def run(binary):
    ctx=mp.get_context("spawn")
    for cap,pattern,mode in itertools.product(CAPS,PATTERNS,MODES):
        with tempfile.TemporaryDirectory() as td:
            l,p=str(pathlib.Path(td)/"l.db"),str(pathlib.Path(td)/"p.db")
            f={w:fixture(pattern,w) for w in "AB"}
            with connect(p,PROVIDER) as c:
                for k in {x[0] for x in f.values()}:c.execute("INSERT INTO authority VALUES(?,1,1,'1')",(k,))
            jobs={};pipes={}
            def recv(w):
                assert pipes[w].poll(10),(cap,pattern,mode,w)
                return pipes[w].recv()
            try:
                for w in "AB":
                    par,ch=ctx.Pipe();pipes[w]=par
                    _,g,q,_=f[w]
                    jobs[w]=ctx.Process(target=worker,args=(l,p,binary,g,q,cap,mode if w=="A" else "normal",ch,w=="A"))
                    jobs[w].start();ch.close()
                    assert recv(w)=="ready"
                pipes["A"].send("go");assert recv("A")=="acquired"
                pipes["B"].send("go");assert recv("B")=="busy"
                pipes["A"].send("go");assert recv("B")=="acquired"
                for j in jobs.values():j.join(10);assert j.exitcode is not None
                first=[recv(w) if jobs[w].exitcode==0 else None for w in "AB"]
                exits=[jobs[w].exitcode for w in "AB"]
            finally:
                for j in jobs.values():
                    if j.is_alive():j.kill();j.join()
                for pipe in pipes.values():pipe.close()
            def snap():
                payloads={x[0]:x[3] for x in f.values()}
                with sqlite3.connect(l) as lc,sqlite3.connect(p) as pc:
                    def rows(c,t):
                        out=c.execute(f"SELECT k,payload FROM {t} ORDER BY k").fetchall()
                        assert all(payloads[k]==v for k,v in out)
                        return [k for k,_ in out]
                    return [lc.execute("SELECT cap FROM effect_pool").fetchone()[0],rows(lc,"intents"),rows(pc,"effects"),rows(lc,"settlements"),lc.execute("SELECT coalesce(sum(units),0) FROM intents").fetchone()[0]]
            initial=snap()
            def call(w,c):
                _,g,q,_=f[w];return advance(l,p,binary,g,q,c,"normal")
            conflict=call("A",(cap+1)%3);assert snap()==initial
            retries=[call(w,cap) for w in "AB"];final=snap()
            repeats=[call(w,cap) for w in "AB"];assert snap()==final
            immutable=0
            with sqlite3.connect(l) as c:
                for op in ("UPDATE effect_pool SET cap=0","DELETE FROM effect_pool"):
                    try:c.execute(op)
                    except sqlite3.IntegrityError:immutable+=1
            yield dict(cap=cap,pattern=pattern,mode=mode,busy=1,first=first,exits=exits,initial=initial,conflict=conflict,retries=retries,repeats=repeats,final=final,immutable=immutable)
def oracle(cap,pattern,mode):
    a,b=[fixture(pattern,w)[0] for w in "AB"]
    allowed={a} if cap else set()
    if cap and (a==b or cap==2):allowed.add(b)
    effects={b} if b in allowed else set()
    settled=effects.copy()
    if cap and mode!="intent":effects.add(a)
    if cap and mode in ("normal","settlement"):settled.add(a)
    status=["settled" if k in allowed else "budget" for k in (a,b)]
    exit_a={"normal":0,"intent":81,"provider":82,"settlement":83}[mode] if cap else 0
    def projection(e,s):return [cap,sorted(allowed),sorted(e),sorted(s),len(allowed)]
    return dict(cap=cap,pattern=pattern,mode=mode,busy=1,first=[None if exit_a else status[0],status[1]],exits=[exit_a,0],initial=projection(effects,settled),conflict="cap_conflict",retries=status,repeats=status,final=projection(allowed,allowed),immutable=2)
def audit(rows):
    truth=[oracle(*x) for x in itertools.product(CAPS,PATTERNS,MODES)]
    assert len(rows)==len(truth)
    for r,t in zip(rows,truth,strict=True):assert r==t,(r,t)
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["run","audit"]);a.add_argument("file");a.add_argument("--bin",default="/tmp/verified-eval");o=a.parse_args();p=pathlib.Path(o.file)
    if o.mode=="run":
        rows=list(run(o.bin));p.write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    else:rows=[json.loads(x) for x in p.read_text().splitlines()]
    audit(rows);corrupt=0
    for field,val in [("busy",0),("conflict","settled"),("immutable",0)]:
        mutated=rows.copy();mutated[0]=dict(mutated[0],**{field:val})
        try:audit(mutated)
        except AssertionError:corrupt+=1
    m=dict(cases=len(rows),busy=sum(r["busy"] for r in rows),exits=sum(bool(x) for r in rows for x in r["exits"]),final_effects=sum(len(r["final"][2]) for r in rows),cap_conflicts=sum(r["conflict"]=="cap_conflict" for r in rows),immutable=sum(r["immutable"] for r in rows),corruptions_rejected=corrupt)
    m["gates"]=[len(rows)==36,m["busy"]==36,m["exits"]==18,m["cap_conflicts"]==36 and m["immutable"]==72,corrupt==3,all(r["final"][4]<=r["cap"] for r in rows)]
    m["gates_passed"]=sum(m["gates"]);print(json.dumps(m,sort_keys=True))
if __name__=="__main__":main()
