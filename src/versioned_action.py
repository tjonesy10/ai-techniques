"""Trusted local review registration with scoped trace and epoch-checked effects."""
import json
from contextlib import closing
from src.event_store import EventStore, canonical
from src.checked_action import digest, RULES, MAX_TIME
from src.retraction import coarse
from src.reasoning import classify
from src.trace_gate import audit

class ReviewCoordinator(EventStore):
    def __init__(self,path):
        super().__init__(path)
        with closing(self._connect()) as db,db:
            db.executescript("""
              CREATE TABLE IF NOT EXISTS policy(singleton INTEGER PRIMARY KEY CHECK(singleton=1),epoch INTEGER NOT NULL, audit_required INTEGER NOT NULL);
              INSERT OR IGNORE INTO policy VALUES(1,1,0);
              CREATE TABLE IF NOT EXISTS proposals(op_id TEXT PRIMARY KEY,binding TEXT NOT NULL,body TEXT NOT NULL,epoch INTEGER NOT NULL);
              CREATE TABLE IF NOT EXISTS receipts(op_id TEXT PRIMARY KEY,binding TEXT NOT NULL,destination TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS transitions(seq INTEGER PRIMARY KEY,kind TEXT NOT NULL,epoch INTEGER NOT NULL,op_id TEXT);
            """)
    @staticmethod
    def _policy(db):
        return db.execute("SELECT epoch,audit_required FROM policy WHERE singleton=1").fetchone()
    def advance(self,expected,require_audit=False):
        if type(expected) is not int or type(require_audit) is not bool:raise ValueError("policy type")
        with closing(self._connect()) as db,db:
            db.execute("BEGIN IMMEDIATE")
            epoch,_=self._policy(db)
            if epoch!=expected:return False
            db.execute("UPDATE policy SET epoch=?, audit_required=? WHERE singleton=1",(epoch+1,int(require_audit)))
            db.execute("INSERT INTO transitions(kind,epoch) VALUES('policy',?)",(epoch+1,))
            return True
    def _task(self,db,job):
        epoch,required=self._policy(db)
        state={}
        for key in ("approval","quality","veto","audit","destination"):
            scope=job+"/"+key
            events=[json.loads(r[0]) for r in db.execute("SELECT payload FROM events WHERE key=?",(scope,))]
            state[key]=coarse(events,{"key":scope,"allowed_keys":[scope],"kind":"snapshot","as_of":MAX_TIME,"known_through":MAX_TIME})
        facts=[]
        for key in ("approval","quality","veto","audit"):
            s=state[key]
            if s["status"]=="known" and type(s["value"]) is bool:
                facts += [{"id":"event:"+e,"literal":key if s["value"] else "~"+key} for e in s["evidence"]]
        rules=[{"id":r["id"],"premises":list(r["premises"]),"head":r["head"]} for r in RULES]
        if required:
            rules[0]["premises"].append("audit")
            rules.append({"id":"deny-audit","premises":["~audit"],"head":"~release"})
        dest=state["destination"]
        destination=dest["value"] if dest["status"]=="known" and type(dest["value"]) is str and dest["value"] else None
        return epoch,{"facts":facts,"rules":rules,"query":"release"},destination

    def register(self,op_id,job,destination,trace):
        """Only trusted coordinator may register; this is not human approval.
        Immutable binding includes observed epoch; retries cannot re-register under new policy.
        """
        if any(type(s) is not str or not s for s in (op_id,job,destination)) or type(trace) is not list:
            raise ValueError("invalid proposal")
        body={"op_id":op_id,"job":job,"destination":destination,"trace":trace}
        payload=canonical(body)
        with closing(self._connect()) as db,db:
            db.execute("BEGIN IMMEDIATE")
            old=db.execute("SELECT binding,body FROM proposals WHERE op_id=?",(op_id,)).fetchone()
            if old:
                if old[1]!=payload:raise ValueError("immutable proposal collision")
                return old[0]
            epoch,_=self._policy(db);binding=digest({"proposal":body,"epoch":epoch})
            db.execute("INSERT INTO proposals VALUES(?,?,?,?)",(op_id,binding,payload,epoch))
            return binding

    def execute(self,op_id,binding,mode="epoch_trace"):
        if mode not in ("truth","trace","epoch_trace"):raise ValueError("unknown mode")
        with closing(self._connect()) as db,db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT binding,body,epoch FROM proposals WHERE op_id=?",(op_id,)).fetchone()
            if row is None:return "unregistered"
            if row[0]!=binding:return "collision"
            body=json.loads(row[1]);review_epoch=row[2]
            if digest({"proposal":body,"epoch":review_epoch})!=binding:return "collision"
            old=db.execute("SELECT binding,destination FROM receipts WHERE op_id=?",(op_id,)).fetchone()
            if old:return "already_applied" if old==(binding,body["destination"]) else "collision"
            epoch,task,dest=self._task(db,body["job"])
            if mode=="epoch_trace" and epoch!=review_epoch:return "stale_epoch"
            if dest!=body["destination"] or classify(task)!="supported":return "blocked_truth"
            if mode!="truth":
                trace=body["trace"]
                try:
                    if not trace or trace[-1]["claim"]!="release" or audit({**task,"trace":trace})["first_error"] is not None:return "blocked_trace"
                except (ValueError,KeyError,TypeError,AttributeError,IndexError):
                    return "blocked_trace"
            db.execute("INSERT INTO receipts VALUES(?,?,?)",(op_id,binding,dest))
            db.execute("INSERT INTO transitions(kind,epoch,op_id) VALUES('effect',?,?)",(epoch,op_id))
            return "applied"
    def inspect(self):
        with closing(self._connect()) as db:
            return {"receipts":db.execute("SELECT op_id,destination FROM receipts ORDER BY op_id").fetchall(),
                    "transitions":db.execute("SELECT kind,epoch,op_id FROM transitions ORDER BY seq").fetchall()}
