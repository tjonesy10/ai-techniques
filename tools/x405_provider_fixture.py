import itertools, json, multiprocessing as mp, sqlite3, sys, tempfile
from pathlib import Path

def worker(role, pipe):
    while True:
        msg = pipe.recv()
        if msg is None:
            break
        path, policy, initial, cached = msg
        with sqlite3.connect(path, timeout=2) as db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            grant, generation = db.execute("SELECT grant_bit, generation FROM authority").fetchone()
            effects = db.execute("SELECT actor, grant_bit, generation FROM effects ORDER BY rowid").fetchall()
            if role == "query":
                result = [grant, bool(effects)]
            elif role == "V":
                db.execute("UPDATE authority SET grant_bit=?", (initial,))
                result = "assigned"
            elif role == "P":
                if initial != "pending":
                    result = "none"
                elif not grant or generation != 0 or (policy == "fenced" and effects):
                    result = "blocked"
                else:
                    db.execute("INSERT INTO effects VALUES ('P', ?, ?)", (grant,generation))
                    result = "committed"
            elif role == "R":
                known = bool(effects) if policy == "fenced" else cached[1]
                allowed = cached[0] if policy == "cached" else grant
                if known:
                    result = "settled"
                elif not allowed:
                    result = "denied"
                else:
                    if policy == "fenced":
                        generation += 1
                        db.execute("UPDATE authority SET generation=?", (generation,))
                    db.execute("INSERT INTO effects VALUES ('R', ?, ?)", (grant,generation))
                    result = "committed"
            elif role == "snapshot":
                result = {"grant":grant, "generation":generation, "effects":[list(e) for e in effects]}
            else:
                raise ValueError(role)
            db.commit()
        pipe.send(result)
    pipe.close()

def main(output):
    ctx = mp.get_context("spawn")
    workers = {}
    for role in ("query","P","R","V","snapshot"):
        parent, child = ctx.Pipe()
        p = ctx.Process(target=worker, args=(role,child))
        p.start()
        child.close()
        workers[role]=(parent,p)
    def send(role, path, policy, init, cached=None):
        pipe,p = workers[role]
        pipe.send((path,policy,init,cached))
        if not pipe.poll(3):
            raise TimeoutError(role)
        return pipe.recv()
    try:
        with tempfile.TemporaryDirectory() as d, open(output,"w") as f:
            for i,(policy,state,grant,assigned,order) in enumerate(itertools.product(
                    ("cached","atomic","fenced"),("historical","pending","absent"),(0,1),(0,1),
                    itertools.permutations("PRV"))):
                path=str(Path(d)/f"{i}.db")
                with sqlite3.connect(path) as db:
                    db.executescript("CREATE TABLE authority(grant_bit INT, generation INT); CREATE TABLE effects(actor TEXT, grant_bit INT, generation INT);")
                    db.execute("INSERT INTO authority VALUES (?,0)",(grant,))
                    if state=="historical":
                        db.execute("INSERT INTO effects VALUES ('H',1,0)")
                cached=send("query",path,policy,state)
                events=[]
                for op in order:
                    result=send(op,path,policy,assigned if op=="V" else state,cached)
                    snap=send("snapshot",path,policy,state)
                    events.append({"op":op,"result":result,"snapshot":snap})
                f.write(json.dumps({"policy":policy,"state":state,"grant":grant,"assigned":assigned,
                    "order":"".join(order),"cached":cached,"events":events},sort_keys=True)+"\n")
    finally:
        for pipe,p in workers.values():
            if p.is_alive(): pipe.send(None)
        for pipe,p in workers.values():
            p.join(3)
            if p.is_alive():
                p.terminate(); p.join()
            pipe.close()
if __name__=="__main__":
    main(sys.argv[1])
