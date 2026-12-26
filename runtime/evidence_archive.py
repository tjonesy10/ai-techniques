"""Local content-addressed source and complete event archive in the authority transaction."""
import hashlib
import json
import os
from contextlib import closing
from runtime import async_review as auth
from runtime import evidence_board as board

SCHEMA="""
CREATE TABLE IF NOT EXISTS objects(digest TEXT PRIMARY KEY, data BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS journal(seq INTEGER PRIMARY KEY,event_id TEXT NOT NULL,envelope TEXT NOT NULL,outcome TEXT NOT NULL,replay INTEGER NOT NULL,FOREIGN KEY(envelope) REFERENCES objects(digest));
"""
def initialize(path):
    auth.initialize(path)
    with closing(board.connect(path)) as db:db.executescript(SCHEMA)
def sha(data):return hashlib.sha256(data).hexdigest()
def put(db,data):
    digest=sha(data)
    db.execute('INSERT OR IGNORE INTO objects VALUES(?,?)',(digest,data))
    # A collision or pre-existing corrupt object is never silently overwritten.
    assert get(db,digest)==data
    return digest
def get(db,digest):
    row=db.execute('SELECT data FROM objects WHERE digest=?',(digest,)).fetchone()
    if row is None or sha(row[0])!=digest:raise ValueError('missing or corrupt archived object')
    return row[0]
def archive_guard(db,event):
    if event['op'] not in ('propose','result','publish'):return True
    c=board.current(db,event['case'])
    if c is None or not c[-1]:return True # board itself rejects unavailable/scope mismatch
    try:
        get(db,c[2]);get(db,c[3])
    except ValueError:return False
    return True
def dispatch(path,event_id,event,claim=None,evidence=None,provenance=None,crash=None):
    event=dict(event)
    with closing(board.connect(path)) as db:
        db.execute('BEGIN IMMEDIATE')
        if event['op']=='observe':
            assert isinstance(claim,bytes) and (evidence is None or isinstance(evidence,bytes)) and provenance
            ch=put(db,claim);eh=None if evidence is None else put(db,evidence)
            event['claim']=ch;event['observed']=eh
        else:
            assert claim is None and evidence is None and provenance is None
            ch=eh=None
        envelope={'core':event,'claim_blob':ch,'evidence_blob':eh,'provenance':provenance}
        ed=put(db,board.canonical(envelope).encode())
        old=db.execute('SELECT payload_hash,outcome FROM receipts WHERE event_id=?',(event_id,)).fetchone()
        if old:
            outcome=old[1] if old[0]==ed else 'event-conflict';replayed=old[0]==ed
        else:
            outcome=auth.action(db,event) if archive_guard(db,event) else 'archive-corrupt'
            db.execute('INSERT INTO receipts VALUES(?,?,?)',(event_id,ed,outcome));replayed=False
        db.execute('INSERT INTO journal(event_id,envelope,outcome,replay) VALUES(?,?,?,?)',(event_id,ed,outcome,int(replayed)))
        if crash=='before':os._exit(73)
        db.commit()
        if crash=='after':os._exit(74)
        return {'outcome':outcome,'replay':replayed}
def archive_manifest(path):
    with closing(board.connect(path)) as db:
        objects=[[digest,len(get(db,digest))] for digest, in db.execute('SELECT digest FROM objects ORDER BY digest')]
        journal=[list(r) for r in db.execute('SELECT * FROM journal ORDER BY seq')]
    return {'objects':objects,'journal':journal}
def replay(source,target):
    """No original dataset/model is needed: replay stored envelopes and raw source objects."""
    initialize(target)
    with closing(board.connect(source)) as db:
        for obj, in db.execute('SELECT digest FROM objects'):get(db,obj)
        for seq,eid,dig,out,replayed in db.execute('SELECT * FROM journal ORDER BY seq'):
            raw=get(db,dig);env=json.loads(raw);event=env['core']
            c=env['claim_blob'];e=env['evidence_blob']
            claim=None if c is None else get(db,c);evidence=None if e is None else get(db,e)
            if event['op']=='observe':
                if c!=event['claim'] or e!=event['observed']:raise ValueError('source envelope digest mismatch')
            elif c is not None or e is not None or env['provenance'] is not None:raise ValueError('unexpected source bytes')
            result=dispatch(target,eid,event,claim,evidence,env['provenance'])
            if result!={'outcome':out,'replay':bool(replayed)}:raise ValueError('journal outcome mismatch')
    assert archive_manifest(source)==archive_manifest(target) and auth.snapshot(source)==auth.snapshot(target)
