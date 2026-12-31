"""Bounded uncertainty, revision and prepublication verification."""
import argparse,gzip,hashlib,hmac,itertools,json,sqlite3,tempfile,time,statistics
from pathlib import Path
from functools import lru_cache
from tools import x584_causal_evidence as base
from tools import x585_verifier as verify

MODES=("exact","interval","missing","contradictory","incomplete")
def enc(v):return json.dumps(v,sort_keys=True,separators=(",",":"))
def signature(body):return hmac.new(b"X585-public-fixture",enc(body).encode(),hashlib.sha256).hexdigest()
def context(c,mode):
    return dict(id=c["id"]+":"+mode,revision=c["revision"],setting=list(c["setting"]),fn=c["fn"],target=c["target"],allowed=list(c["allowed"]),complete=mode!="incomplete")
@lru_cache(maxsize=None)
def table(s,f):
    return {flags:{q:tuple(base.distribution({"setting":s,"fn":f},flags,q)) for q in base.QUERIES} for flags in base.FLAGS}
def response(c,ctx,q,mode):
    pair=table(tuple(ctx["setting"]),ctx["fn"])[c["flags"]][q]
    if mode=="missing":bounds=None
    elif mode=="contradictory":bounds=[[0,0],[0,0]]
    elif mode=="interval":
        shift=4 if base.QUERIES.index(q)%2==0 else -4
        bounds=[[max(0,v+shift-8),min(128,v+shift+8)] for v in pair]
    else:bounds=[[v,v] for v in pair]
    b=dict(id=ctx["id"],revision=ctx["revision"],context=hashlib.sha256(enc(ctx).encode()).hexdigest(),q=q,bounds=bounds)
    return dict(b,mac=signature(b))

def compatible(t,flags,r):
    return r["bounds"] is None or all(lo<=v<=hi for v,(lo,hi) in zip(t[flags][r["q"]],r["bounds"]))

class Gate:
    def __init__(self,p):
        self.db=sqlite3.connect(p)
        self.db.executescript("""
        CREATE TABLE current(id TEXT PRIMARY KEY, revision INTEGER, context TEXT);
        CREATE TABLE evidence(id TEXT, revision INTEGER,q TEXT,body TEXT,PRIMARY KEY(id,revision,q));
        CREATE TABLE decisions(id TEXT,revision INTEGER,label INTEGER,PRIMARY KEY(id,revision));
        """)
    def set_context(self,c):
        with self.db:
            old=self.db.execute("SELECT revision,context FROM current WHERE id=?",(c["id"],)).fetchone()
            if old and (old[0]>c["revision"] or old[0]==c["revision"] and old[1]!=enc(c)):return False
            self.db.execute("INSERT OR REPLACE INTO current VALUES(?,?,?)",(c["id"],c["revision"],enc(c)))
        return True
    def current(self,c):
        return self.db.execute("SELECT revision,context FROM current WHERE id=?",(c["id"],)).fetchone()==(c["revision"],enc(c))
    def admit(self,c,r,q):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if not self.current(c) or not verify.valid(c,r,q):return False
            old=self.db.execute("SELECT body FROM evidence WHERE id=? AND revision=? AND q=?",(c["id"],c["revision"],q)).fetchone()
            if old:return old[0]==enc(r)
            self.db.execute("INSERT INTO evidence VALUES(?,?,?,?)",(c["id"],c["revision"],q,enc(r)))
            return True
        finally:self.db.commit()
    def publish(self,c,proposed):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if not self.current(c):return False
            rows=[json.loads(x[0]) for x in self.db.execute("SELECT body FROM evidence WHERE id=? AND revision=? ORDER BY rowid",(c["id"],c["revision"]))]
            if len(rows)>2:return False
            try:confirmed=verify.check(c,rows)
            except ValueError:return False
            if type(proposed) not in (int,type(None)) or proposed!=confirmed:return False
            old=self.db.execute("SELECT label FROM decisions WHERE id=? AND revision=?",(c["id"],c["revision"])).fetchone()
            if old:return old==(confirmed,)
            self.db.execute("INSERT INTO decisions VALUES(?,?,?)",(c["id"],c["revision"],confirmed))
            return True
        finally:self.db.commit()

def solve(g,c,mode,arm):
    ctx=context(c,mode);assert g.set_context(ctx)
    t=table(tuple(ctx["setting"]),ctx["fn"]);flags=list(base.FLAGS);receipts=[]
    labels={f:base.label(t[f][ctx["target"]]) for f in flags}
    avail=ctx["allowed"][:]
    while ctx["complete"] and flags and len({labels[f] for f in flags})>1 and avail and len(receipts)<2:
        def score(q):
            groups={}
            for f in flags:groups.setdefault(t[f][q],[]).append(f)
            return sum(len(v) for v in groups.values() if len({labels[f] for f in v})>1)
        q=min(avail,key=score) if arm=="active" else avail[0]
        avail.remove(q)
        r=response(c,ctx,q,mode);assert g.admit(ctx,r,q)
        flags=[f for f in flags if compatible(t,f,r)];receipts.append(r)
    labs={labels[f] for f in flags};proposed=next(iter(labs)) if ctx["complete"] and len(labs)==1 else None
    assert g.publish(ctx,proposed)
    return [ctx["id"],ctx["revision"],proposed,[[r["q"],r["bounds"],r["mac"]] for r in receipts]]

def controls(path):
    g=Gate(path);c=next(iter(base.cohort()));ctx=context(c,"exact");g.set_context(ctx)
    x=response(c,ctx,"X","exact");z=response(c,ctx,"Z","exact");assert g.admit(ctx,x,"X")
    def reauth(r,**kv):
        b={k:v for k,v in dict(r,**kv).items() if k!="mac"};return dict(b,mac=signature(b))
    flags=[
        not g.admit(ctx,dict(x,mac="0"*64),"X"),
        not g.admit(ctx,z,"X"),
        not g.admit(ctx,reauth(x,id="wrong"),"X"),
        not g.admit(ctx,reauth(x,bounds=[[10,2],[0,128]]),"X"),
        not g.admit(ctx,reauth(x,bounds=[[0,0],[0,0]]),"X"),
        not g.publish(ctx,99)]
    c2=dict(c,revision=2,allowed=());ctx2=context(c2,"exact");g.set_context(ctx2)
    flags.extend([not g.admit(ctx2,response(c2,ctx2,"X","exact"),"X"),not g.publish(ctx,0)])
    assert all(flags);g.db.close();return flags

def run(out):
    rows0={};timings=[];ref_metrics={}
    with tempfile.TemporaryDirectory() as d:
        for rep in range(4):
            for arm in (("active","fixed") if rep%2==0 else ("fixed","active")):
                table.cache_clear();verify.expected.cache_clear()
                cpu=time.process_time();wall=time.monotonic()
                g=Gate(Path(d)/f"{rep}-{arm}.db")
                rows=[solve(g,c,m,arm) for c in base.cohort() for m in MODES]
                g.db.close()
                elapsed=time.process_time()-cpu;duration=time.monotonic()-wall
                digest=hashlib.sha256(enc(rows).encode()).hexdigest()
                if rep==0:rows0[arm]=rows
                else:assert digest==hashlib.sha256(enc(rows0[arm]).encode()).hexdigest()
                timings.append(dict(repeat=rep,arm=arm,cpu_s=elapsed,wall_s=duration,digest=digest))
        rejected=controls(Path(d)/"controls.db")
    return dict(rows=rows0,timings=timings,rejected=rejected)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",required=True);a=p.parse_args()
    Path(a.output).write_bytes(gzip.compress((enc(run(a.output))+"\n").encode(),mtime=0))
