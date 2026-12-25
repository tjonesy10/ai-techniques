"""Paired generated cases and real synchronized SQLite writer/publication races."""
import json, random, tempfile, time, multiprocessing as mp
from pathlib import Path
from derived_memory import View
from derived_publication import Publisher, POLICIES

OPS = ("count","sum","min","max","bag")
EDITS = ("metadata","unrelated","value","insert","delete","none")
VIEWS = tuple(View(0,op) for op in OPS)
def fixture(seed, i):
    rng = random.Random(seed*1000+i)
    rows = {j:(j%4,rng.randint(-20,20),0) for j in range(64)}
    kind = EDITS[i%6]
    rid=rng.choice([j for j in rows if j%4==0])
    old=rows[rid]
    if kind=="metadata": change=(rid,old,(0,old[1],1))
    elif kind=="unrelated":
        rid += 1; old=rows[rid]; change=(rid,old,(1,old[1]+100,0))
    elif kind=="value": change=(rid,old,(0,old[1]+100,0))
    elif kind=="insert": change=(64,None,(0,100,0))
    elif kind=="delete": change=(rid,old,None)
    else: change=None
    return rows,change,(i//6)%5,kind

def worker(path, change, gate, queue, publish):
    s=Publisher(path,VIEWS)
    gate.wait(10)
    if publish: out=s.publish("race","q","semantic")
    else: out=s.apply("event",0,[change])
    queue.put(out)
    s.close()

def run(root):
    out=[]
    for seed in (6601,6602):
        for i in range(48):
            rows,ch,view,kind=fixture(seed,i)
            for policy in POLICIES:
                path=str(root/f"{seed}-{i}-{policy}.db")
                start=time.perf_counter()
                s=Publisher(path,VIEWS,rows)
                q=s.read("q",view,0)
                if ch: s.apply("event",0,[ch])
                p=s.publish("p","q",policy)
                assert s.publish("p","q",policy)==p
                try: s.publish("p","different",policy)
                except ValueError: pass
                else: raise AssertionError("collision")
                stored=s.con.execute("SELECT * FROM publications").fetchall()
                assert len(stored)==1
                s.close()
                out.append(dict(seed=seed,i=i,kind=kind,read=q,publication=p,stored=stored,elapsed=time.perf_counter()-start))
    ctx=mp.get_context("fork")
    races=[]
    for i in range(24):
        rows,ch,_,_=fixture(6601,6*i+2)
        # A sum mutation changes the candidate; both serialization orders allowed.
        path=str(root/f"race-{i}.db")
        s=Publisher(path,VIEWS,rows); q=s.read("q",1,0); s.close()
        gate=ctx.Barrier(2); queue=ctx.Queue()
        ps=[ctx.Process(target=worker,args=(path,ch,gate,queue,p)) for p in (False,True)]
        for p in ps:p.start()
        receipts=[queue.get(timeout=15) for _ in ps]
        for p in ps:p.join(15); assert p.exitcode==0
        s=Publisher(path,VIEWS)
        pub=next(x for x in receipts if "accepted" in x)
        assert s.publish("race","q","semantic")==pub
        stored=s.con.execute("SELECT * FROM publications").fetchall()
        assert s.revision()==1
        s.close()
        races.append(dict(i=i,read=q,publication=pub,stored=stored,event=next(x for x in receipts if "accepted" not in x)))
    return dict(cases=out,races=races)
if __name__=="__main__":
    import sys
    root=Path(sys.argv[1]);root.mkdir(exist_ok=True)
    print(json.dumps(run(root),separators=(",",":")))
