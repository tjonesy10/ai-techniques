import itertools, json, multiprocessing as mp, os, sqlite3, sys, tempfile
from pathlib import Path

def state(db):
    grant,gen=db.execute("SELECT grant_bit,generation FROM authority").fetchone()
    return {"grant":grant,"generation":gen,"effects":[list(r) for r in db.execute("SELECT actor,grant_bit,generation FROM effects ORDER BY rowid")]}

def apply(db,op,policy,initial,assigned,cached):
    s=state(db); grant=s["grant"]; gen=s["generation"]; effects=s["effects"]
    if op=="V":
        db.execute("UPDATE authority SET grant_bit=?",(assigned,))
        return "assigned"
    if op=="P":
        if initial!="pending": return "none"
        if not grant or gen!=0 or (policy=="fenced" and effects): return "blocked"
    else:
        if bool(effects) if policy=="fenced" else cached: return "settled"
        if not grant: return "denied"
        if policy=="fenced":
            gen+=1
            db.execute("UPDATE authority SET generation=?",(gen,))
    db.execute("INSERT INTO effects VALUES (?,?,?)",(op,grant,gen))
    return "committed"

def worker(path,pipe,role,op,policy,init,assigned,cached,exitmode):
    db=sqlite3.connect(path,timeout=0)
    db.execute("PRAGMA synchronous=FULL")
    if role!="contender": db.execute("PRAGMA busy_timeout=3000")
    if role=="contender":
        try:
            db.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as e:
            pipe.send(("busy",e.sqlite_errorcode))
            if pipe.recv()!="retry": raise RuntimeError("missing retry")
            db.execute("PRAGMA busy_timeout=3000")
            pipe.send(("retrying",))
            db.execute("BEGIN IMMEDIATE")
        else:
            pipe.send(("unexpected_lock",))
            raise RuntimeError("contender unexpectedly acquired lock")
    else:
        db.execute("BEGIN IMMEDIATE")
    result=apply(db,op,policy,init,assigned,cached)
    if role=="holder":
        pipe.send(("staged",result,state(db)))
        if pipe.recv()!="release": raise RuntimeError("missing release")
        if exitmode=="before_commit": os._exit(71)
    db.commit()
    if role=="holder" and exitmode=="after_commit": os._exit(72)
    pipe.send(("ack",result,state(db)))
    db.close()

def recv(pipe):
    if not pipe.poll(5): raise TimeoutError("IPC")
    return pipe.recv()

def main(out):
    ctx=mp.get_context("fork")
    with tempfile.TemporaryDirectory() as directory, open(out,"w") as f:
        for ix,(policy,init,g,v,order,exitmode) in enumerate(itertools.product(
            ("atomic","fenced"),("historical","pending","absent"),(0,1),(0,1),
            map("".join,itertools.permutations("PRV")),("normal","before_commit","after_commit"))):
            path=str(Path(directory)/f"{ix}.db")
            with sqlite3.connect(path) as db:
                db.executescript("CREATE TABLE authority(grant_bit INT,generation INT); CREATE TABLE effects(actor TEXT,grant_bit INT,generation INT);")
                db.execute("INSERT INTO authority VALUES (?,0)",(g,))
                if init=="historical": db.execute("INSERT INTO effects VALUES ('H',1,0)")
            children=[]
            def spawn(role,op):
                parent,child=ctx.Pipe()
                p=ctx.Process(target=worker,args=(path,child,role,op,policy,init,v,init=="historical",exitmode))
                p.start();child.close();children.append((parent,p))
                return parent,p
            def join(p):
                p.join(5)
                if p.is_alive(): raise TimeoutError("process")
                return p.exitcode
            try:
                a,pa=spawn("holder",order[0]); staged=recv(a)
                b,pb=spawn("contender",order[1]); busy=recv(b)
                b.send("retry"); retry=recv(b)
                a.send("release")
                ack_a=recv(a) if exitmode=="normal" else None
                ec_a=join(pa)
                ack_b=recv(b);ec_b=join(pb)
                with sqlite3.connect(path) as db: after_two=state(db)
                c,pc=spawn("third",order[2]);ack_c=recv(c);ec_c=join(pc)
                with sqlite3.connect(path) as db: final=state(db)
                row=dict(policy=policy,initial=init,grant=g,assigned=v,order=order,exitmode=exitmode,staged=staged,busy=busy,retry=retry,
                         ack_a=ack_a,exitcodes=[ec_a,ec_b,ec_c],ack_b=ack_b,after_two=after_two,ack_c=ack_c,final=final)
                f.write(json.dumps(row,sort_keys=True)+"\n")
            finally:
                for pipe,p in children:
                    if p.is_alive(): p.terminate();p.join(5)
                    pipe.close()

if __name__=="__main__":main(sys.argv[1])
