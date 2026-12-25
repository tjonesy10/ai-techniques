"""Durable local derived memory; split policy is an intentionally unsafe experimental control."""
import sqlite3,json,os
from derived_memory import View,digest,canonical

POLICIES=("global","split","scoped")
def fault(want,point):
    if want==point:os._exit(71)
class Store:
    def __init__(self,path,views,policy,initial=None):
        if policy not in POLICIES:raise ValueError("policy")
        self.views=tuple(views);self.policy=policy
        self.con=sqlite3.connect(path,timeout=10,isolation_level=None)
        self.con.execute("PRAGMA synchronous=FULL")
        self.con.executescript("""
        CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY CHECK(id=1), rev INTEGER NOT NULL, binding TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS source(id INTEGER PRIMARY KEY,grp INTEGER NOT NULL,val INTEGER NOT NULL,meta INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS events(k TEXT PRIMARY KEY, payload TEXT NOT NULL, rev INTEGER UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS cache(view INTEGER PRIMARY KEY, answer TEXT NOT NULL, computed INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS queries(k TEXT PRIMARY KEY, view INTEGER NOT NULL, rev INTEGER NOT NULL, answer TEXT NOT NULL, computed INTEGER NOT NULL, hit INTEGER NOT NULL, scans INTEGER NOT NULL);
        """)
        binding=digest([policy,[[v.group,v.op] for v in views]])
        self.con.execute("BEGIN IMMEDIATE")
        try:
            existing=self.con.execute("SELECT binding FROM meta WHERE id=1").fetchone()
            if existing is None:
                if initial is None:raise ValueError("uninitialized")
                self.con.execute("INSERT INTO meta VALUES (1,0,?)",(binding,))
                self.con.executemany("INSERT INTO source VALUES (?,?,?,?)",[(k,*r) for k,r in initial.items()])
            elif existing!=(binding,):raise ValueError("binding")
            self.con.commit()
        except BaseException:self.con.rollback();raise
    def close(self):self.con.close()
    def revision(self):return self.con.execute("SELECT rev FROM meta WHERE id=1").fetchone()[0]
    def invalidate(self,changes):
        if self.policy=="global":self.con.execute("DELETE FROM cache");return
        dirty=[]
        for (i,) in self.con.execute("SELECT view FROM cache"):
            v=self.views[i]
            if any(v.contribution(old)!=v.contribution(new) for _,old,new in changes):dirty.append((i,))
        self.con.executemany("DELETE FROM cache WHERE view=?",dirty)
    def apply(self,key,expected,changes,crash=None):
        payload=canonical([expected,changes])
        self.con.execute("BEGIN IMMEDIATE")
        try:
            old=self.con.execute("SELECT payload,rev FROM events WHERE k=?",(key,)).fetchone()
            if old:
                if old[0]!=payload:raise ValueError("event collision")
                self.con.commit();return {"key":key,"rev":old[1],"replay":True,"payload":digest(json.loads(payload))}
            if self.revision()!=expected:raise ValueError("stale event")
            for rid,before,after in changes:
                actual=self.con.execute("SELECT grp,val,meta FROM source WHERE id=?",(rid,)).fetchone()
                if actual!=(tuple(before) if before is not None else None) or before==after:raise ValueError("before image")
                if after is None:self.con.execute("DELETE FROM source WHERE id=?",(rid,))
                else:self.con.execute("INSERT OR REPLACE INTO source VALUES (?,?,?,?)",(rid,*after))
            fault(crash,"pre")
            rev=expected+1
            self.con.execute("UPDATE meta SET rev=? WHERE id=1",(rev,))
            self.con.execute("INSERT INTO events VALUES (?,?,?)",(key,payload,rev))
            if self.policy=="split":self.con.commit()
            fault(crash,"mid")
            if self.policy=="split":self.con.execute("BEGIN IMMEDIATE")
            self.invalidate(changes)
            self.con.commit();fault(crash,"post")
            return {"key":key,"rev":rev,"replay":False,"payload":digest(json.loads(payload))}
        except BaseException:self.con.rollback();raise
    def read(self,key,i,expected,crash=None):
        if type(i)is not int or not 0<=i<len(self.views):raise ValueError("view")
        self.con.execute("BEGIN IMMEDIATE")
        try:
            now=self.revision()
            prior=self.con.execute("SELECT view,rev,answer,computed,hit,scans FROM queries WHERE k=?",(key,)).fetchone()
            replay=prior is not None
            if prior:
                if prior[:2]!=(i,expected):raise ValueError("query collision")
                _,rev,answer,computed,hit,scans=prior
            else:
                if now!=expected:raise ValueError("stale request")
                rev=now
                entry=self.con.execute("SELECT answer,computed FROM cache WHERE view=?",(i,)).fetchone()
                hit=int(entry is not None);scans=0
                if hit:answer,computed=entry
                else:
                    v=self.views[i];rows=self.con.execute("SELECT grp,val FROM source").fetchall();scans=len(rows)
                    vals=[val for g,val in rows if v.group is None or g==v.group]
                    if v.op=="count":a=len(vals)
                    elif v.op=="sum":a=sum(vals) if vals else None
                    elif v.op=="min":a=min(vals) if vals else None
                    elif v.op=="max":a=max(vals) if vals else None
                    elif v.op=="bag":a=sorted(vals)
                    else:raise ValueError("op")
                    answer=digest(a);computed=rev
                    self.con.execute("INSERT INTO cache VALUES (?,?,?)",(i,answer,computed))
                self.con.execute("INSERT INTO queries VALUES (?,?,?,?,?,?,?)",(key,i,rev,answer,computed,hit,scans))
            self.con.commit();fault(crash,"query")
            return {"key":key,"view":i,"rev":rev,"answer":answer,"computed":computed,"hit":bool(hit),"scans":scans,"replay":replay,"fresh":rev==now,"current":now}
        except BaseException:self.con.rollback();raise
