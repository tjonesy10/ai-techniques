"""Transactional ownership queue for bounded local research task workers."""
from __future__ import annotations
import json

class WorkerQueue:
    def __init__(self,board):self.board=board;self.db=board.db
    def setup(self,questions,faults):
        self.db.executescript("""
            CREATE TABLE queue(id TEXT PRIMARY KEY,stage TEXT NOT NULL,owner TEXT,prepared TEXT,result TEXT);
            CREATE TABLE events(seq INTEGER PRIMARY KEY AUTOINCREMENT,task TEXT NOT NULL,oldstage TEXT NOT NULL,newstage TEXT NOT NULL,owner TEXT,reason TEXT NOT NULL);
            CREATE TABLE faults(role TEXT PRIMARY KEY,task TEXT NOT NULL,used INTEGER NOT NULL);
        """)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            self.db.executemany('INSERT INTO goal VALUES (?,?,?)',[(q['id'],1,q['question']) for q in questions])
            self.db.executemany('INSERT INTO queue VALUES (?,?,?,?,?)',[(q['id'],'pending',None,None,None) for q in questions])
            self.db.executemany('INSERT INTO faults VALUES (?,?,0)',list(faults.items()))
            self.db.commit()
        except BaseException:self.db.rollback();raise
    def _event(self,task,old,new,owner,reason):
        self.db.execute('INSERT INTO events(task,oldstage,newstage,owner,reason) VALUES (?,?,?,?,?)',(task,old,new,owner,reason))
    def claim(self,role,owner):
        old,new=('pending','proposing') if role=='proposer' else ('prepared','reviewing')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            row=self.db.execute('SELECT id,prepared FROM queue WHERE stage=? ORDER BY id LIMIT 1',(old,)).fetchone()
            if row:
                self.db.execute('UPDATE queue SET stage=?,owner=? WHERE id=?',(new,owner,row[0]));self._event(row[0],old,new,owner,'claim')
            self.db.commit();return row
        except BaseException:self.db.rollback();raise
    def complete(self,role,owner,id,result):
        old='proposing' if role=='proposer' else 'reviewing'
        self.db.execute('BEGIN IMMEDIATE')
        try:
            row=self.db.execute('SELECT stage,owner,prepared FROM queue WHERE id=?',(id,)).fetchone()
            if row[:2]!=(old,owner):raise RuntimeError('claim not owned')
            if role=='proposer':new,prepared,payload,reason='prepared',result['id'],None,'prepared'
            elif result['status'] in ('STALE_SOURCE','STALE_GOAL'):new,prepared,payload,reason='pending',None,None,result['status']
            elif result['status'] in ('PUBLISHED','ALREADY_PUBLISHED') or result['status'].startswith('HOLD_'):
                new,prepared,payload,reason='complete',row[2],json.dumps(result,sort_keys=True),result['status']
            else:raise RuntimeError(result)
            self.db.execute('UPDATE queue SET stage=?,owner=NULL,prepared=?,result=? WHERE id=?',(new,prepared,payload,id))
            self._event(id,old,new,owner,reason);self.db.commit()
        except BaseException:self.db.rollback();raise
    def fault(self,role,id):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            result=self.db.execute('UPDATE faults SET used=1 WHERE role=? AND task=? AND used=0',(role,id))
            ok=result.rowcount==1;self.db.commit();return ok
        except BaseException:self.db.rollback();raise
    def recover_exited(self,owner):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            rows=self.db.execute('SELECT id,stage FROM queue WHERE owner=?',(owner,)).fetchall()
            for id,old in rows:
                if old not in ('proposing','reviewing'):raise RuntimeError('unexpected dead owner stage')
                new='pending' if old=='proposing' else 'prepared'
                self.db.execute('UPDATE queue SET stage=?,owner=NULL WHERE id=?',(new,id));self._event(id,old,new,owner,'owner_exit_recovery')
            self.db.commit();return len(rows)
        except BaseException:self.db.rollback();raise
    def done(self):return self.db.execute("SELECT COUNT(*) FROM queue WHERE stage!='complete'").fetchone()[0]==0
    def stage_counts(self):return dict(self.db.execute('SELECT stage,COUNT(*) FROM queue GROUP BY stage'))
