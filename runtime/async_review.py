"""Trusted local asynchronous review ticket adapter. Budget is charged on assignment."""
from contextlib import closing
import os
from runtime import evidence_board as board

SCHEMA="""
CREATE TABLE IF NOT EXISTS dispatch_budget(stage INT PRIMARY KEY, cap INT NOT NULL CHECK(cap>=0), used INT NOT NULL DEFAULT 0 CHECK(used BETWEEN 0 AND cap), required INT NOT NULL CHECK(required IN (1,2)));
CREATE TABLE IF NOT EXISTS tickets(ticket TEXT PRIMARY KEY, case_id TEXT NOT NULL, goal INT NOT NULL, revision INT NOT NULL, expected TEXT NOT NULL, reviewer_group TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('pending','resolved','stale')), verdict INT CHECK(verdict BETWEEN 0 AND 2), UNIQUE(case_id,goal,revision,reviewer_group));
"""
def initialize(path):
    board.initialize(path)
    with closing(board.connect(path)) as db:db.executescript(SCHEMA)
def scope(e):return tuple(e[k] for k in ('case','goal','revision','expected'))
def current_match(db,s):
    c,g,r,x=s;state=board.current(db,c)
    return state is not None and (g,r,x)==(state[0],state[1],state[3]) and bool(state[5])
def configure(db,e):
    s,cap,req=e['stage'],e['cap'],e['required']
    if type(s) is not int or type(cap) is not int or type(req) is not int or s<=0 or cap<0 or req not in (1,2):return 'invalid'
    row=db.execute('SELECT cap,required FROM dispatch_budget WHERE stage=?',(s,)).fetchone()
    if row is not None:return 'already-configured' if row==(cap,req) else 'configuration-conflict'
    if board.stage_limit(db,{'stage':s,'cap':cap})!='registered':return 'configuration-conflict'
    db.execute('INSERT INTO dispatch_budget(stage,cap,required) VALUES(?,?,?)',(s,cap,req))
    return 'configured'
def assign(db,e):
    s=scope(e);c,g,r,x=s;group=e['group'];ticket=e['ticket']
    if not current_match(db,s):return 'stale-or-unavailable'
    b=db.execute('SELECT required FROM dispatch_budget WHERE stage=?',(r,)).fetchone()
    if b is None:return 'unconfigured'
    if group not in ('A','B') or b[0]==1 and group!='A':return 'invalid-group'
    t=db.execute('SELECT case_id,goal,revision,expected,reviewer_group FROM tickets WHERE ticket=?',(ticket,)).fetchone()
    if t is not None:return 'already-assigned' if t==(*s,group) else 'ticket-conflict'
    t=db.execute('SELECT ticket FROM tickets WHERE case_id=? AND goal=? AND revision=? AND reviewer_group=?',(c,g,r,group)).fetchone()
    if t is not None:return 'already-assigned'
    take=db.execute('UPDATE dispatch_budget SET used=used+1 WHERE stage=? AND used<cap',(r,))
    if not take.rowcount:return 'dispatch-exhausted'
    db.execute('INSERT INTO tickets VALUES(?,?,?,?,?,?,?,NULL)',(ticket,*s,group,'pending'));return 'assigned'
def result(db,e):
    s=scope(e);ticket=e['ticket'];group=e['group'];v=e['verdict']
    if type(v) is not int or v not in (0,1,2):return 'invalid'
    t=db.execute('SELECT case_id,goal,revision,expected,reviewer_group,status,verdict FROM tickets WHERE ticket=?',(ticket,)).fetchone()
    if t is None:return 'unknown-ticket'
    if t[:5]!=(*s,group):return 'ticket-conflict'
    if t[5]!='pending':return 'already-completed' if t[6]==v else 'result-conflict'
    if not current_match(db,s):
        db.execute("UPDATE tickets SET status='stale',verdict=? WHERE ticket=?",(v,ticket));return 'stale-result'
    db.execute("UPDATE tickets SET status='resolved',verdict=? WHERE ticket=?",(v,ticket))
    c,g,r,x=s
    req=db.execute('SELECT required FROM dispatch_budget WHERE stage=?',(r,)).fetchone()[0]
    votes=db.execute("SELECT reviewer_group,verdict FROM tickets WHERE case_id=? AND goal=? AND revision=? AND expected=? AND status='resolved' ORDER BY reviewer_group",s).fetchall()
    if len(votes)<req:return 'awaiting-agreement'
    if len({y for _,y in votes})!=1:return 'disagreement'
    y=votes[0][1];reviewer='+'.join(a for a,_ in votes)
    kw=dict(zip(('case','goal','revision','expected'),s))
    reviewed=board.action(db,dict(op='review',**kw,stage=r,verdict=y,reviewer=reviewer));assert reviewed=='reviewed'
    released=board.action(db,dict(op='publish',**kw))
    assert released in ('published','insufficient')
    return released
def action(db,e):
    op=e['op']
    if op=='configure':return configure(db,e)
    if op=='assign':return assign(db,e)
    if op=='result':return result(db,e)
    if op in ('observe','request','propose'):return board.action(db,e)
    return 'invalid-op'  # no route to direct review/publish
def dispatch(path,event_id,event,crash=None):
    digest=board.digest(event)
    with closing(board.connect(path)) as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT payload_hash,outcome FROM receipts WHERE event_id=?',(event_id,)).fetchone()
        if row:
            db.commit();return {'outcome':row[1] if row[0]==digest else 'event-conflict','replay':row[0]==digest}
        end=action(db,event)
        db.execute('INSERT INTO receipts VALUES(?,?,?)',(event_id,digest,end))
        if crash=='before':os._exit(73)
        db.commit()
        if crash=='after':os._exit(74)
        return {'outcome':end,'replay':False}
def snapshot(path):
    tables=board.dump(path)
    with closing(board.connect(path)) as db:
        tables['dispatch_budget']=[list(r) for r in db.execute('SELECT * FROM dispatch_budget ORDER BY stage')]
        tables['tickets']=[list(r) for r in db.execute('SELECT * FROM tickets ORDER BY ticket')]
    return tables
