"""W0 event provenance and current projection fenced through local publication."""
import json,sqlite3
from contextlib import closing
from runtime.persistent_worker import canon,hash_of,SCOPES,METRICS
from . import claim_source_fixture as source, generation_effect_fixture as gen, split_generation_release_fixture as split
from .proposal_acceptance_fixture import no_duplicates

FIELDS=("task","rev","source_rev","scope","metric","value","receipt")

def project(db,report):
    """Independent Python recomputation against actual current W0 rows."""
    if set(report)!=set(FIELDS) or report["scope"] not in SCOPES or report["metric"] not in METRICS:return None
    task,rev,src,scope,metric,value,receipt=(report[k] for k in FIELDS)
    if db.execute("SELECT MAX(rev) FROM requirements WHERE task=?",(task,)).fetchone()!=(rev,):return None
    specs=[json.loads(x[0]) for x in db.execute("SELECT spec FROM requirements WHERE task=? AND rev=?",(task,rev))]
    if specs!=[[scope,metric]]:return None
    row=db.execute("SELECT version,digest FROM source ORDER BY version DESC LIMIT 1").fetchone()
    rows=[list(x) for x in db.execute("SELECT site,units,amount FROM rows ORDER BY rowid")]
    if row!=(src,hash_of(rows)):return None
    relevant=[r for r in rows if r[0]==scope]
    expected=len(relevant) if metric=="count" else sum(r[1 if metric=="units" else 2] for r in relevant) if relevant else None
    key=(task,rev,src,canon([scope,metric]))
    if value!=expected or receipt!=hash_of([*key,expected]):return None
    if db.execute("SELECT value,receipt FROM reports WHERE task=? AND rev=? AND source_rev=? AND plan=?",key).fetchone()!=(value,receipt):return None
    return rows

def event_identity(db,report,rows):
    selected=[];specs=[]
    for key,body in db.execute("SELECT id,body FROM events ORDER BY id"):
        e=json.loads(body,object_pairs_hook=no_duplicates)
        if e.get("id")!=key:return None
        if e.get("op")=="source":
            if e.get("rev",0)>report["source_rev"]:return None
            if e.get("rev")==report["source_rev"]:
                if e.get("rows")!=rows:return None
                selected.append(e)
        elif e.get("op")=="require" and e.get("task")==report["task"]:
            if e.get("rev",0)>report["rev"]:return None
            if e.get("rev")==report["rev"]:
                if (e.get("scope"),e.get("metric"))!=(report["scope"],report["metric"]):return None
                specs.append(e)
    if len(selected)!=1 or not specs:return None
    return hash_of([selected,specs])

def material(db,report,bound):
    rows=project(db,report)
    if rows is None:return None
    evidence=event_identity(db,report,rows) if bound else None
    if bound and evidence is None:return None
    return hash_of(dict(report=report,event_identity=evidence,bound=bound)),hash_of(rows)

def request_for(identity):
    return f"report{identity} tenant1 supplier task7 1 fake-v1 deterministic-v1 fixture-v1 complete act 1 1 1 1 0 0\n".encode()

def provision(local,k,identity):
    with closing(gen.connect(local)) as db:
        db.executescript(source.LOCAL_SCHEMA)
        db.execute("INSERT INTO claim_source_binding VALUES(?,?)",(k,identity))

def publish(s,l,p,k,gate,evidence,report,bound,crash="",*,locked=None,timeout=8):
    try:
        with closing(split.open_existing(s,timeout)) as db:
            db.execute("BEGIN IMMEDIATE")
            result=material(db,report,bound)
            if result is None:return "hold_source"
            identity,rows_digest=result
            if locked is not None:locked()
            cert=(identity,report["source_rev"],rows_digest,request_for(identity))
            result=split._publish(l,p,k,1,gate,evidence,crash,timeout,None,cert)
            db.execute("COMMIT")
            return result
    except (sqlite3.OperationalError,ValueError,TypeError,KeyError,AttributeError):
        return "hold_unavailable"
