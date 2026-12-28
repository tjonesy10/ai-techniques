"""Local typed intent facade for W0. Fixture credentials, not a trust service."""
import hashlib
import hmac
import json
import os

from runtime import persistent_worker as w

SIGNER = "fixture-reviewer"
KEYS = {SIGNER: b"X450-public-test-reviewer-key", "other": b"X450-public-other-key"}
PLANS = tuple((s, m) for s in sorted(w.SCOPES) for m in sorted(w.METRICS))
FIELDS = {"task", "rev", "offer", "signer", "epoch", "mode", "plan"}
REPORT_FIELDS = {"task", "rev", "source_rev", "scope", "metric", "value", "receipt"}


def connect(path):
    c = w.connect(path)
    c.execute("PRAGMA busy_timeout=1000")
    c.executescript("""
    CREATE TABLE IF NOT EXISTS intent_offers(task TEXT,rev INTEGER,digest TEXT,body TEXT,
      PRIMARY KEY(task,rev,digest));
    CREATE TABLE IF NOT EXISTS intent_approvals(task TEXT,rev INTEGER,body TEXT,tag TEXT,
      PRIMARY KEY(task,rev));
    CREATE TABLE IF NOT EXISTS intent_grants(task TEXT PRIMARY KEY,epoch INTEGER,allowed INTEGER);
    CREATE TRIGGER IF NOT EXISTS intent_offer_no_update BEFORE UPDATE ON intent_offers
      BEGIN SELECT RAISE(ABORT,'immutable offer'); END;
    CREATE TRIGGER IF NOT EXISTS intent_offer_no_delete BEFORE DELETE ON intent_offers
      BEGIN SELECT RAISE(ABORT,'immutable offer'); END;
    CREATE TRIGGER IF NOT EXISTS intent_approval_no_update BEFORE UPDATE ON intent_approvals
      BEGIN SELECT RAISE(ABORT,'immutable approval'); END;
    CREATE TRIGGER IF NOT EXISTS intent_approval_no_delete BEFORE DELETE ON intent_approvals
      BEGIN SELECT RAISE(ABORT,'immutable approval'); END;
    """)
    return c


def sign(body):
    """Only for the simulated, separate local authorized actor."""
    return hmac.new(KEYS[body["signer"]], b"X450/intent/v1\x00"+w.canon(body).encode(),
                    hashlib.sha256).hexdigest()


def plan_ok(plan):
    return type(plan) is list and len(plan) == 2 and all(type(x) is str for x in plan) and tuple(plan) in PLANS


def offer_body(task, rev, prompt, options):
    if (type(task) is not str or not task or len(task)>200 or type(rev) is not int or rev<1
            or type(prompt) is not str or not prompt or len(prompt)>1000 or type(options) is not list
            or not 1<=len(options)<=len(PLANS) or not all(plan_ok(x) for x in options)
            or len({tuple(x) for x in options})!=len(options)):
        raise ValueError("bad offer")
    return dict(task=task, rev=rev, prompt=prompt, options=options)


def current_offer(c, task):
    rows = c.execute("SELECT digest,body FROM intent_offers WHERE task=? AND rev="
                     "(SELECT MAX(rev) FROM intent_offers WHERE task=?) ORDER BY digest", (task,task)).fetchall()
    if len(rows)!=1:
        return None
    digest, raw = rows[0]
    try:
        body=json.loads(raw)
        expected=offer_body(body["task"],body["rev"],body["prompt"],body["options"])
        if body != expected or body["task"] != task or w.hash_of(body)!=digest:
            return None
        return digest,body
    except (ValueError,TypeError,KeyError):
        return None


def open_offer(path, task, rev, prompt, options):
    body=offer_body(task,rev,prompt,options)
    digest=w.hash_of(body)
    c=connect(path)
    try:
        c.execute("BEGIN IMMEDIATE")
        prev=c.execute("SELECT MAX(rev) FROM intent_offers WHERE task=?",(task,)).fetchone()[0]
        if prev is not None and rev<prev:
            return {"status":"held"}
        added=c.execute("INSERT OR IGNORE INTO intent_offers VALUES(?,?,?,?)",
                        (task,rev,digest,w.canon(body))).rowcount
        c.execute("INSERT OR IGNORE INTO intent_grants VALUES(?,1,1)",(task,))
        status="conflict" if current_offer(c,task) is None else "opened" if added else "replay"
        c.commit()
        return {"status":status,"digest":digest}
    finally:
        c.close()


def set_grant(path,task,allowed):
    """Trusted fixture policy change; every change advances the epoch."""
    if type(allowed) is not bool:
        raise ValueError("grant")
    c=connect(path)
    try:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("UPDATE intent_grants SET epoch=epoch+1,allowed=? WHERE task=?",(int(allowed),task)).rowcount!=1:
            raise ValueError("unknown task")
        result=c.execute("SELECT epoch FROM intent_grants WHERE task=?",(task,)).fetchone()[0]
        c.commit()
        return result
    finally:
        c.close()


def validate(c,body,tag):
    if type(body) is not dict or set(body)!=FIELDS or type(tag) is not str:
        return None
    if (type(body["task"]) is not str or type(body["rev"]) is not int or body["rev"]<1
            or type(body["epoch"]) is not int or body["epoch"]<1 or body["signer"]!=SIGNER
            or type(body["offer"]) is not str or type(body["mode"]) is not str):
        return None
    try:
        if not hmac.compare_digest(sign(body),tag):
            return None
    except (TypeError,ValueError):
        return None
    active=current_offer(c,body["task"])
    if active is None:
        return None
    digest,offer=active
    if body["offer"]!=digest or body["rev"]!=offer["rev"]:
        return None
    if c.execute("SELECT epoch,allowed FROM intent_grants WHERE task=?",(body["task"],)).fetchone()!=(body["epoch"],1):
        return None
    mode,plan=body["mode"],body["plan"]
    if mode=="none" and plan is None:
        return "none"
    if not plan_ok(plan):
        return None
    if (mode=="select" and plan in offer["options"]) or (mode=="correct" and plan not in offer["options"]):
        return "approved"
    return None


def approve(path,body,tag,crash_before_commit=False):
    c=connect(path)
    try:
        c.execute("BEGIN IMMEDIATE")
        valid=validate(c,body,tag)
        if valid!="approved":
            return {"status":valid or "held"}
        task,rev=body["task"],body["rev"]
        encoded=w.canon(body)
        prior=c.execute("SELECT body,tag FROM intent_approvals WHERE task=? AND rev=?",(task,rev)).fetchone()
        if prior:
            return {"status":"replay" if prior==(encoded,tag) else "held"}
        # No approval may create or overwrite an already existing typed revision.
        previous=c.execute("SELECT MAX(rev) FROM requirements WHERE task=?",(task,)).fetchone()[0]
        if previous is not None and previous>=rev:
            return {"status":"held"}
        c.execute("INSERT INTO intent_approvals VALUES(?,?,?,?)",(task,rev,encoded,tag))
        w.ingest(c,dict(id="intent:"+w.hash_of(body),op="require",task=task,rev=rev,
                        scope=body["plan"][0],metric=body["plan"][1]))
        if crash_before_commit:
            os._exit(77)
        c.commit()
        return {"status":"accepted"}
    finally:
        c.close()


def eligible(c,task):
    active=current_offer(c,task)
    if active is None:
        return None
    rev=active[1]["rev"]
    prior=c.execute("SELECT body,tag FROM intent_approvals WHERE task=? AND rev=?",(task,rev)).fetchone()
    if prior is None:
        return None
    body=json.loads(prior[0])
    if body.get("task")!=task or body.get("rev")!=rev or validate(c,body,prior[1])!="approved":
        return None
    current=c.execute("SELECT MAX(rev) FROM requirements WHERE task=?",(task,)).fetchone()[0]
    specs=c.execute("SELECT spec FROM requirements WHERE task=? AND rev=?",(task,rev)).fetchall()
    if current!=rev or specs!=[(w.canon(body["plan"]),)]:
        return None
    source=c.execute("SELECT version,digest FROM source ORDER BY version DESC LIMIT 1").fetchone()
    rows=c.execute("SELECT site,units,amount FROM rows ORDER BY rowid").fetchall()
    if source is None or w.hash_of(rows)!=source[1]:
        return None
    return dict(task=task,rev=rev,scope=body["plan"][0],metric=body["plan"][1],source_rev=source[0]),rows


def generate(path,task,crash_after_commit=False):
    c=connect(path)
    try:
        c.execute("BEGIN IMMEDIATE")
        active=eligible(c,task)
        if active is None:
            return {"status":"held"}
        result=w.execute(c,dict(active[0],decision="act"))
        c.commit()
        if crash_after_commit:
            os._exit(93)
        return {"status":result["decision"],"report":{k:result[k] for k in REPORT_FIELDS}}
    finally:
        c.close()


def read_current(path,task,report):
    c=connect(path)
    try:
        c.execute("BEGIN IMMEDIATE")
        active=eligible(c,task)
        if active is None or type(report) is not dict or set(report)!=REPORT_FIELDS:
            return False
        plan,rows=active
        if any(type(report[k]) is not type(v) or report[k]!=v for k,v in plan.items()):
            return False
        selected=[r for r in rows if r[0]==plan["scope"]]
        metric=plan["metric"]
        value=len(selected) if metric=="count" else sum(r[1 if metric=="units" else 2] for r in selected) if selected else None
        key=(task,plan["rev"],plan["source_rev"],w.canon([plan["scope"],metric]))
        receipt=w.hash_of([*key,value])
        return (type(report["value"]) is type(value) and report["value"]==value and report["receipt"]==receipt
                and c.execute("SELECT value,receipt FROM reports WHERE task=? AND rev=? AND source_rev=? AND plan=?",key).fetchone()==(value,receipt))
    finally:
        c.close()
