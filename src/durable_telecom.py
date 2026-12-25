"""Local cooperating executor for the Telecom shadow. No real device or API."""
import hashlib,json,sqlite3
from contextlib import closing
from pathlib import Path
MODES=("fresh_toggle","scope_receipt","setter_receipt","goal_scope_receipt","goal_setter_receipt")
def binding(plan):
    return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(",",":")).encode()).hexdigest()
class Executor:
    def __init__(self,path):
        self.path=Path(path)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY CHECK(id=1),enabled INTEGER NOT NULL,scope_rev INTEGER NOT NULL,world_rev INTEGER NOT NULL,goal_epoch INTEGER NOT NULL,active INTEGER NOT NULL);
                INSERT OR IGNORE INTO state VALUES(1,0,0,0,1,1);
                CREATE TABLE IF NOT EXISTS receipts(op_key TEXT PRIMARY KEY,binding TEXT NOT NULL,outcome TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS log(seq INTEGER PRIMARY KEY,event TEXT NOT NULL);
            """)
    @staticmethod
    def _state(db):
        return list(db.execute("SELECT enabled,scope_rev,world_rev,goal_epoch,active FROM state WHERE id=1").fetchone())
    def read(self):
        with closing(sqlite3.connect(self.path)) as db:return self._state(db)
    def plan(self,key,mode):
        if mode not in MODES:raise ValueError("mode")
        s=self.read()
        return {"key":key,"mode":mode,"scope_rev":s[1],"goal_epoch":s[3],"desired":1}
    @staticmethod
    def _write(db,before,after,kind,**extra):
        db.execute("UPDATE state SET enabled=?,scope_rev=?,world_rev=?,goal_epoch=?,active=? WHERE id=1",after)
        db.execute("INSERT INTO log(event) VALUES (?)",(json.dumps({"kind":kind,"before":before,"after":after,**extra},sort_keys=True),))
    def _transaction(self,fn,timeout,hook):
        with closing(sqlite3.connect(self.path,timeout=timeout)) as db:
            try:db.execute("BEGIN IMMEDIATE")
            except sqlite3.OperationalError as ex:
                if ex.sqlite_errorcode==sqlite3.SQLITE_BUSY:return "busy"
                raise
            try:
                result=fn(db)
                if hook is not None:hook()
                db.commit();return result
            except BaseException:
                db.rollback();raise
    def user(self,action,timeout=5,hook=None):
        def go(db):
            before=self._state(db);after=before[:]
            if action=="restore":after[0]=1
            elif action=="unrelated":after[2]+=1
            elif action=="cancel":after[0]=0;after[3]+=1;after[4]=0;after[2]+=1
            elif action=="renew":after[3]+=1;after[4]=1;after[2]+=1
            else:raise ValueError("user action")
            if after[0]!=before[0]:after[1]+=1;after[2]+=1
            self._write(db,before,after,"user",action=action)
            return "user_committed"
        return self._transaction(go,timeout,hook)
    def dispatch(self,plan,timeout=5,hook=None):
        mode=plan["mode"]
        if mode not in MODES or plan["desired"]!=1:raise ValueError("plan")
        key=plan["key"];b=binding(plan)
        def go(db):
            before=self._state(db);after=before[:]
            old=db.execute("SELECT binding,outcome FROM receipts WHERE op_key=?",(key,)).fetchone()
            if mode!="fresh_toggle" and old:
                outcome="replay_"+old[1] if old[0]==b else "collision"
            elif mode.startswith("goal_") and (not before[4] or before[3]!=plan["goal_epoch"]):
                outcome="stale_goal"
            elif "scope" in mode and before[1]!=plan["scope_rev"]:
                outcome="stale_scope"
            else:
                after[0]=1 if "setter" in mode else 1-before[0]
                if after[0]!=before[0]:after[1]+=1;after[2]+=1
                outcome="applied" if after[0]!=before[0] else "noop"
                if mode!="fresh_toggle":db.execute("INSERT INTO receipts VALUES (?,?,?)",(key,b,outcome))
            self._write(db,before,after,"dispatch",plan=plan,binding=b,outcome=outcome)
            return outcome
        return self._transaction(go,timeout,hook)
    def inspect(self):
        with closing(sqlite3.connect(self.path)) as db:
            return {"state":self._state(db),"receipts":[list(r) for r in db.execute("SELECT * FROM receipts ORDER BY op_key")],"log":[json.loads(r[0]) for r in db.execute("SELECT event FROM log ORDER BY seq")]}
