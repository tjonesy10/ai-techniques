"""Local current-report settlement over the actual W0 SQLite provider."""
import json
from runtime.verified.adapters import authenticated_receipt_fixture as auth
from runtime.verified.adapters.proposal_acceptance_fixture import no_duplicates
from runtime.persistent_worker import canon, hash_of, SCOPES, METRICS

TASK_IDS={"volume":1,"revenue":2,"orders":3}
FIELDS={"task","rev","source_rev","scope","metric","value","receipt"}

def report_payload(report):
    return canon({k:report[k] for k in FIELDS}).encode()

def reference_check(payload,c,expected,receipt):
    if type(payload) is not bytes or len(payload)>8192 or auth.digest(payload)!=expected[3]:return False
    row=c.execute("SELECT payload FROM report_observation WHERE provider=? AND effect=?",(receipt[0],receipt[4])).fetchone()
    if row is None or row[0]!=payload:return False
    r=json.loads(payload.decode(),object_pairs_hook=no_duplicates)
    if type(r) is not dict or set(r)!=FIELDS:return False
    if (type(r["task"]) is not str or TASK_IDS.get(r["task"])!=expected[1] or
        any(type(r[k]) is not int or r[k]<1 for k in ("rev","source_rev")) or
        type(r["scope"]) is not str or r["scope"] not in SCOPES or
        type(r["metric"]) is not str or r["metric"] not in METRICS or
        (r["value"] is not None and type(r["value"]) is not int) or
        type(r["receipt"]) is not str):return False
    current=c.execute("SELECT MAX(rev) FROM requirements WHERE task=?",(r["task"],)).fetchone()[0]
    if current!=r["rev"]:return False
    specs=[json.loads(x[0]) for x in c.execute("SELECT spec FROM requirements WHERE task=? AND rev=?",(r["task"],current))]
    if specs!=[[r["scope"],r["metric"]]]:return False
    source=c.execute("SELECT version,digest FROM source ORDER BY version DESC LIMIT 1").fetchone()
    if source is None or source[0]!=r["source_rev"]:return False
    rows=c.execute("SELECT site,units,amount FROM rows ORDER BY rowid").fetchall()
    if hash_of(rows)!=source[1]:return False
    relevant=[x for x in rows if x[0]==r["scope"]]
    if r["metric"]=="count":value=len(relevant)
    elif not relevant:value=None
    else:value=sum(x[1 if r["metric"]=="units" else 2] for x in relevant)
    key=(r["task"],r["rev"],r["source_rev"],canon([r["scope"],r["metric"]]))
    if r["value"]!=value or hash_of([*key,value])!=r["receipt"]:return False
    return c.execute("SELECT value,receipt FROM reports WHERE task=? AND rev=? AND source_rev=? AND plan=?",key).fetchone()==(value,r["receipt"])

def release(local,provider,gate,receipt,payload,hook=None,crash=False):
    return auth.publish(local,provider,gate,tuple(receipt[:3]),1,receipt,hook=hook,crash=crash,
                        semantic_check=lambda c,e,r:reference_check(payload,c,e,r))
