"""Transactional local task publication; no external effects or general natural language."""
from __future__ import annotations
import json, os, sqlite3
try:
    from .claim_expression import digest
    from .research_query import query
    from .text_query_board import ReferenceIndex
except ImportError:
    from claim_expression import digest
    from research_query import query
    from text_query_board import ReferenceIndex
class ResearchTaskBoard:
    def __init__(self,path):
        self.db=sqlite3.connect(path,timeout=10,isolation_level=None)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS source(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS goal(id TEXT PRIMARY KEY, version INTEGER NOT NULL, text TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS prepared(id TEXT PRIMARY KEY, goal TEXT NOT NULL, version INTEGER NOT NULL, dependency TEXT NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS publication(id TEXT PRIMARY KEY, goal TEXT NOT NULL, version INTEGER NOT NULL, dependency TEXT NOT NULL, payload TEXT NOT NULL);
        """)
    def close(self):self.db.close()
    def _begin(self):self.db.execute('BEGIN IMMEDIATE')
    def _points(self):return {i:json.loads(p) for i,p in self.db.execute('SELECT id,payload FROM source')}
    def _goal(self,id):return self.db.execute('SELECT version,text FROM goal WHERE id=?',(id,)).fetchone()
    def initialize(self,points,id,text):
        self._begin()
        try:
            self.db.executemany('INSERT INTO source VALUES (?,?)',[(k,json.dumps(v,sort_keys=True)) for k,v in points.items()])
            self.db.execute('INSERT INTO goal VALUES (?,?,?)',(id,1,text));self.db.commit()
        except BaseException:self.db.rollback();raise
    def change(self,upserts,withdrawals):
        self._begin()
        try:
            self.db.executemany('INSERT OR REPLACE INTO source VALUES (?,?)',[(p['id'],json.dumps(p,sort_keys=True)) for p in upserts])
            self.db.executemany('DELETE FROM source WHERE id=?',[(i,) for i in withdrawals]);self.db.commit()
        except BaseException:self.db.rollback();raise
    def revise(self,id,text):
        self._begin()
        try:
            self.db.execute('UPDATE goal SET version=version+1,text=? WHERE id=?',(text,id));self.db.commit()
        except BaseException:self.db.rollback();raise
    def prepare(self,id):
        self._begin()
        try:
            version,text=self._goal(id);points=self._points();dep=ReferenceIndex(points).dependency(text);output=query(text,points)
            key=digest(['prepared-v1',id,version,dep,output])
            self.db.execute('INSERT OR IGNORE INTO prepared VALUES (?,?,?,?,?)',(key,id,version,dep,json.dumps(output,sort_keys=True)))
            self.db.commit();return dict(id=key,goal=id,version=version,dependency=dep,output=output)
        except BaseException:self.db.rollback();raise
    def publish(self,prepared_id,crash=None):
        self._begin()
        def finish(status,publication=None,output=None):
            self.db.commit();return dict(status=status,publication=publication,output=output)
        try:
            row=self.db.execute('SELECT goal,version,dependency,payload FROM prepared WHERE id=?',(prepared_id,)).fetchone()
            if not row:return finish('MISSING_PREPARED')
            goal,version,dep,payload=row;output=json.loads(payload)
            if digest(['prepared-v1',goal,version,dep,output])!=prepared_id:return finish('CORRUPT_PREPARED')
            current,text=self._goal(goal)
            if current!=version:return finish('STALE_GOAL')
            points=self._points()
            if ReferenceIndex(points).dependency(text)!=dep:return finish('STALE_SOURCE')
            if query(text,points)!=output:return finish('CORRUPT_PREPARED')
            if output['status']!='READY':return finish('HOLD_'+output['status'])
            key=digest(['publication-v1',goal,version,dep])
            existing=self.db.execute('SELECT payload FROM publication WHERE id=?',(key,)).fetchone()
            if existing:
                if json.loads(existing[0])!=output:return finish('CORRUPT_PUBLICATION')
                return finish('ALREADY_PUBLISHED',key,output)
            self.db.execute('INSERT INTO publication VALUES (?,?,?,?,?)',(key,goal,version,dep,payload))
            if crash=='before_commit':os._exit(71)
            self.db.commit()
            if crash=='after_commit':os._exit(72)
            return dict(status='PUBLISHED',publication=key,output=output)
        except BaseException:self.db.rollback();raise
    def current(self,id):
        self.db.execute('BEGIN')
        try:
            version,text=self._goal(id);points=self._points();dep=ReferenceIndex(points).dependency(text);want=query(text,points)
            out=[]
            for key,payload in self.db.execute('SELECT id,payload FROM publication WHERE goal=? AND version=? AND dependency=?',(id,version,dep)):
                if key==digest(['publication-v1',id,version,dep]) and json.loads(payload)==want and want['status']=='READY':out.append(dict(id=key,output=want))
            self.db.commit();return out
        except BaseException:self.db.rollback();raise
