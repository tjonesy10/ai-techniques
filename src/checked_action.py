"""Synthetic local work coordinator: evidence, certificates, revision and effect in one DB.

This is a trusted-process interface, not a remote authorization boundary.
"""
from contextlib import closing
from hashlib import sha256
import json
from src.event_store import EventStore, canonical
from src.retraction import coarse
from src.reasoning import certified

KEYS = ("approval", "quality", "veto", "destination")
MAX_TIME = 2**63 - 1
RULES = [
    {"id":"allow","premises":["approval","quality","~veto"],"head":"release"},
    {"id":"deny-approval","premises":["~approval"],"head":"~release"},
    {"id":"deny-quality","premises":["~quality"],"head":"~release"},
    {"id":"deny-veto","premises":["veto"],"head":"~release"},
]

def digest(value):
    return sha256(canonical(value).encode()).hexdigest()

def verify(task, result):
    """Check positive proof and negative countermodel without trusting solver labels."""
    if result.get("status") != "supported":
        return False
    facts = {f["id"]:f["literal"] for f in task["facts"]}
    rules = {r["id"]:r for r in task["rules"]}
    proof, counter = result.get("positive",{}), result.get("negative",{})
    if proof.get("kind") != "proof" or counter.get("kind") != "countermodel":
        return False
    seen, used = set(), set()
    for step in proof.get("steps",[]):
        ident = step["id"]
        if ident in used:
            return False
        used.add(ident)
        if step["kind"] == "fact" and ident in facts:
            seen.add(facts[ident])
        elif step["kind"] == "rule" and ident in rules and set(rules[ident]["premises"]) <= seen:
            seen.add(rules[ident]["head"])
        else:
            return False
    model = set(counter.get("literals",[]))
    vocabulary = set(facts.values()) | {r["head"] for r in rules.values()} | {p for r in rules.values() for p in r["premises"]}
    return ("release" in seen and "~release" not in model and model <= vocabulary
            and set(facts.values()) <= model
            and all(not set(r["premises"]) <= model or r["head"] in model for r in rules.values()))

class Coordinator(EventStore):
    def __init__(self,path):
        super().__init__(path)
        with closing(self._connect()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS effects(op_id TEXT PRIMARY KEY, job TEXT NOT NULL, binding TEXT NOT NULL, destination TEXT NOT NULL)")

    def _snapshot(self,db,job):
        state = {}
        for field in KEYS:
            key=f"{job}/{field}"
            events=[json.loads(r[0]) for r in db.execute("SELECT payload FROM events WHERE key=?", (key,))]
            state[field]=coarse(events,{"key":key,"allowed_keys":[key],"kind":"snapshot","as_of":MAX_TIME,"known_through":MAX_TIME})
        facts=[]
        for key in KEYS[:3]:
            value=state[key]
            if value["status"]=="known" and type(value["value"]) is bool:
                facts.append({"id":f"state:{key}","literal":key if value["value"] else "~"+key})
        task={"facts":facts,"rules":RULES,"query":"release"}
        destination=state["destination"]
        if destination["status"]!="known" or type(destination["value"]) is not str or not destination["value"]:
            destination=None
        else:
            destination=destination["value"]
        revision=digest({"job":job,"state":state,"rules":RULES})
        return revision, task, destination

    def plan(self,job,op_id):
        with closing(self._connect()) as db, db:
            db.execute("BEGIN")
            revision,task,destination=self._snapshot(db,job)
            return {"job":job,"op_id":op_id,"revision":revision,"destination":destination,"certificate":certified(task)}

    def execute(self,plan,mode="bound"):
        """Modes share exactly the same local idempotent destination.
        cached = stale plan; current = recheck fresh support and same destination;
        bound = require exact evidence revision and certificate. Receipt retries
        return original receipt even after correction, never re-execute.
        """
        if mode not in ("cached","current","bound"):
            raise ValueError("invalid mode")
        job,op_id=plan["job"],plan["op_id"]
        binding=digest(plan)
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            prior=db.execute("SELECT job,binding,destination FROM effects WHERE op_id=?",(op_id,)).fetchone()
            if prior:
                return "already_applied" if prior==(job,binding,plan["destination"]) else "collision"
            if mode == "cached":
                if plan["certificate"]["status"]!="supported" or not plan["destination"]:
                    return "blocked"
            else:
                revision,task,destination=self._snapshot(db,job)
                if mode=="bound" and revision!=plan["revision"]:
                    return "stale"
                if destination is None or destination!=plan["destination"]:
                    return "blocked"
                result=plan["certificate"] if mode=="bound" else certified(task)
                try:
                    valid=verify(task,result)
                except (KeyError,TypeError,AttributeError):
                    valid=False
                if not valid:
                    return "blocked"
            db.execute("INSERT INTO effects VALUES (?,?,?,?)",(op_id,job,binding,plan["destination"]))
            return "applied"

    def effects(self):
        with closing(self._connect()) as db:
            return db.execute("SELECT op_id,job,destination FROM effects ORDER BY op_id").fetchall()
