"""Read-only local evidence workbench. The database and source text are untrusted data."""
import argparse
import hashlib
import json
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path

def connect(path):
    db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
    db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
    return db
def digest(b):return hashlib.sha256(b).hexdigest()
def blob(db,key):
    row=db.execute('SELECT data FROM objects WHERE digest=?',(key,)).fetchone()
    if row is None or digest(row[0])!=key:raise ValueError('archive-corrupt')
    return row[0]
def scope(db,case,goal=None,revision=None):
    if (goal is None)!=(revision is None):raise ValueError('goal and revision must be supplied together')
    if goal is None:
        row=db.execute('SELECT case_id,goal,revision,claim,expected,observed,available FROM cases WHERE case_id=?',(case,)).fetchone()
    else:
        row=db.execute('SELECT case_id,goal,revision,claim,expected,observed,available FROM snapshots WHERE case_id=? AND goal=? AND revision=?',(case,goal,revision)).fetchone()
    return row
def material(db,row,text=False):
    if row is None:return {'state':'unknown-scope'}
    case,g,r,c,x,o,a=row
    curr=db.execute('SELECT goal,revision FROM cases WHERE case_id=?',(case,)).fetchone()
    out=dict(case=case,goal=g,revision=r,historical=curr!=(g,r),claim_hash=c,expected_hash=x,observed_hash=o,available=bool(a),state='verified' if a else 'source-unavailable',claim_byte_hash=None,evidence_byte_hash=None)
    try:
        claim=blob(db,c);out['claim_byte_hash']=digest(claim)
        if a:
            if o!=x:raise ValueError('archive-corrupt')
            evidence=blob(db,x);out['evidence_byte_hash']=digest(evidence)
            if text:out['evidence_text']=evidence.decode('utf-8',errors='replace')
        if text:out['claim_text']=claim.decode('utf-8',errors='replace')
    except ValueError:
        out.update(state='archive-corrupt',available=False,claim_byte_hash=None,evidence_byte_hash=None)
        out.pop('claim_text',None);out.pop('evidence_text',None)
    return out
def source(db,case,goal=None,revision=None,text=False):
    return material(db,scope(db,case,goal,revision),text)
def seen_provenance(db,case,g,r):
    # Journal is an archive, not an instruction stream; decode only bound observations.
    sql="""SELECT j.seq,j.outcome,o.data,j.envelope FROM journal j JOIN objects o ON o.digest=j.envelope
    WHERE json_extract(CAST(o.data AS TEXT),'$.core.op')='observe'
      AND json_extract(CAST(o.data AS TEXT),'$.core.case')=?
      AND json_extract(CAST(o.data AS TEXT),'$.core.goal')=?
      AND json_extract(CAST(o.data AS TEXT),'$.core.revision')=? ORDER BY j.seq"""
    rows=[]
    for seq,out,b,h in db.execute(sql,(case,g,r)):
        if digest(b)!=h:raise ValueError('archive-corrupt')
        z=json.loads(b);rows.append({'seq':seq,'outcome':out,'source':z['provenance'],'observed_hash':z['evidence_blob']})
    return rows
def detail(db,case,goal=None,revision=None,include_provenance=True):
    info=source(db,case,goal,revision)
    if info['state']=='unknown-scope':return info
    g,r,x=info['goal'],info['revision'],info['expected_hash']
    info['proposal']=None;info['review']=None;info['publication']=None
    if info['state']=='verified':
        key=(case,g,r,x)
        p=db.execute('SELECT model,receipt,verdict,confidence FROM proposals WHERE case_id=? AND goal=? AND revision=? AND expected=?',key).fetchone()
        v=db.execute('SELECT reviewer,verdict FROM reviews WHERE case_id=? AND goal=? AND revision=? AND expected=?',key).fetchone()
        pub=db.execute('SELECT verdict FROM publications WHERE case_id=? AND goal=? AND revision=? AND expected=?',key).fetchone()
        info['proposal']=None if p is None else dict(zip(('model','receipt','verdict','confidence'),p))
        info['review']=None if v is None else {'reviewer':v[0],'verdict':v[1]}
        if pub and (not v or pub[0]!=v[1] or pub[0] not in (0,1)):
            info.update(state='archive-corrupt',available=False,review=None,publication=None,proposal=None)
        else:
            info['publication']=None if pub is None else pub[0]
            info['state']='published' if pub else 'unreviewed' if v is None else 'insufficient' if v[1]==2 else 'reviewed'
    if include_provenance:
        try:info['observations']=seen_provenance(db,case,g,r)
        except (ValueError,sqlite3.DatabaseError):
            info.update(state='archive-corrupt',available=False,review=None,publication=None,proposal=None,observations=[])
    return info
def history(db,case):
    current=scope(db,case)
    if current is None:return []
    return [detail(db,case,g,r,False) for g,r in db.execute('SELECT goal,revision FROM snapshots WHERE case_id=? ORDER BY revision,goal',(case,))]
def inbox(db):
    cases=[detail(db,c,include_provenance=False) for c, in db.execute('SELECT case_id FROM cases ORDER BY case_id')]
    counts=Counter(r['state'] for r in cases)
    tickets=[]
    sql="""SELECT t.ticket,t.case_id,t.goal,t.revision,t.reviewer_group,t.status,c.goal,c.revision
    FROM tickets t JOIN cases c ON t.case_id=c.case_id ORDER BY t.ticket"""
    for ticket,case,g,r,group,status,cg,cr in db.execute(sql):
        if status=='pending' or status=='stale':tickets.append({'ticket':ticket,'case':case,'goal':g,'revision':r,'group':group,'status':status,'historical':(g,r)!=(cg,cr)})
    statuses={r['case']:r['state'] for r in cases}
    requests=[dict(case=c,goal=g,revision=r,expected_hash=x) for c,g,r,x in db.execute('SELECT q.case_id,q.goal,q.revision,q.expected FROM requests q JOIN cases c ON (q.case_id,q.goal,q.revision,q.expected)=(c.case_id,c.goal,c.revision,c.expected) ORDER BY q.case_id') if statuses[c]=='source-unavailable']
    return {'counts':dict(counts),'cases':[dict(case=r['case'],goal=r['goal'],revision=r['revision'],state=r['state']) for r in cases],'tickets':tickets,'source_requests':requests}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('db',type=Path);commands=p.add_subparsers(dest='cmd',required=True)
    commands.add_parser('summary');commands.add_parser('inbox')
    for k in ('case','history','source'):
        c=commands.add_parser(k);c.add_argument('case')
        if k!='history':c.add_argument('--goal',type=int);c.add_argument('--revision',type=int)
        if k=='source':c.add_argument('--text',action='store_true')
    a=p.parse_args()
    with closing(connect(a.db)) as db:
        if a.cmd=='summary':out=inbox(db)['counts']
        elif a.cmd=='inbox':out=inbox(db)
        elif a.cmd=='history':out=history(db,a.case)
        elif a.cmd=='case':out=detail(db,a.case,a.goal,a.revision)
        else:out=source(db,a.case,a.goal,a.revision,a.text)
    print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
