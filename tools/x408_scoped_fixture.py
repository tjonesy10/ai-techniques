import itertools,json,multiprocessing as mp,os,sqlite3,sys,tempfile
from pathlib import Path

def rows(db):
    return [list(r) for r in db.execute("SELECT scope, key, payload, actor, grant_bit FROM effects ORDER BY rowid")]

def apply(db,req,policy):
    scope,key,payload,actor=req
    if policy=="key":
        old=db.execute("SELECT scope,key,payload,actor,grant_bit FROM effects WHERE key=?",(key,)).fetchone()
    else:
        old=db.execute("SELECT scope,key,payload,actor,grant_bit FROM effects WHERE scope=? AND key=?",(scope,key)).fetchone()
    if old:
        if policy=="bound" and old[2]!=payload:return ["conflict",None]
        return ["settled",list(old)]
    grant=db.execute("SELECT allowed FROM grants WHERE scope=?",(scope,)).fetchone()[0]
    if not grant:return ["denied",None]
    effect=[scope,key,payload,actor,grant]
    db.execute("INSERT INTO effects VALUES (?,?,?,?,?)",effect)
    return ["committed",effect]

def worker(path,pipe,req,policy,holder,exitmode):
    db=sqlite3.connect(path,timeout=3 if holder else 0)
    db.execute("PRAGMA synchronous=FULL")
    if not holder:
        try:db.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as e:
            pipe.send(["busy",e.sqlite_errorcode])
            if pipe.recv()!="retry":raise RuntimeError("retry")
            db.execute("PRAGMA busy_timeout=3000")
            pipe.send(["retrying"])
            db.execute("BEGIN IMMEDIATE")
        else:raise RuntimeError("no contention")
    else:db.execute("BEGIN IMMEDIATE")
    result=apply(db,req,policy)
    if holder:
        pipe.send(["staged",result,rows(db)])
        if pipe.recv()!="release":raise RuntimeError("release")
        if exitmode=="before":os._exit(71)
    db.commit()
    if holder and exitmode=="after":os._exit(72)
    pipe.send(["ack",result,rows(db)])
    db.close()

def recv(pipe):
    if not pipe.poll(5):raise TimeoutError("IPC")
    return pipe.recv()

def main(out):
    ctx=mp.get_context("fork")
    with tempfile.TemporaryDirectory() as directory,open(out,"w") as f:
        for ix,(policy,scenario,ga,gb,reverse,exitmode) in enumerate(itertools.product(
            ("key","scoped","bound"),("identical","conflict","foreign","different_key"),
            (0,1),(0,1),(0,1),("normal","before","after"))):
            path=str(Path(directory)/f"{ix}.db")
            first=["A","k","p","P"]
            second={"identical":["A","k","p","R"],"conflict":["A","k","q","R"],
                    "foreign":["B","k","p","R"],"different_key":["A","j","p","R"]}[scenario]
            requests=[first,second][::(-1 if reverse else 1)]
            with sqlite3.connect(path) as db:
                db.executescript("CREATE TABLE grants(scope TEXT PRIMARY KEY,allowed INTEGER); CREATE TABLE effects(scope TEXT,key TEXT,payload TEXT,actor TEXT,grant_bit INTEGER, UNIQUE(scope,key));")
                db.executemany("INSERT INTO grants VALUES (?,?)",[("A",ga),("B",gb)])
            children=[]
            def spawn(req,holder):
                a,b=ctx.Pipe();p=ctx.Process(target=worker,args=(path,b,req,policy,holder,exitmode))
                p.start();b.close();children.append((a,p));return a,p
            def join(p):
                p.join(5)
                if p.is_alive():raise TimeoutError("process")
                return p.exitcode
            try:
                a,pa=spawn(requests[0],True);staged=recv(a)
                b,pb=spawn(requests[1],False);busy=recv(b)
                b.send("retry");retry=recv(b);a.send("release")
                ack_a=recv(a) if exitmode=="normal" else None
                ea=join(pa);ack_b=recv(b);eb=join(pb)
                with sqlite3.connect(path) as db:final=rows(db)
                f.write(json.dumps(dict(policy=policy,scenario=scenario,ga=ga,gb=gb,reverse=reverse,exitmode=exitmode,requests=requests,staged=staged,busy=busy,retry=retry,ack_a=ack_a,ack_b=ack_b,exitcodes=[ea,eb],final=final),sort_keys=True)+"\n")
            finally:
                for pipe,p in children:
                    if p.is_alive():p.terminate();p.join(5)
                    pipe.close()
if __name__=="__main__":main(sys.argv[1])
