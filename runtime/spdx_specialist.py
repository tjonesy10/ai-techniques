"""Pinned source metadata; sparse recurrent trie with a trusted publication adapter."""
import hashlib
import json
import os
import sqlite3
from dataclasses import dataclass
import numpy as np
from scipy.sparse import csr_matrix

PINS={
'3.27.0':('d46e94e2c78ceede1cfc63cfa0396472d2798d4c','8970ea00c761a7bd7c9f63a6a9572b2d09b8d930',318777),
'3.28.0':('c4a7237ec8f4654e867546f9f409749300f1bf4c','4b7c3d5537191f08dc9771cb0ec5f59fe9c3f9ff',332451),
'3.29.0':('31ba1a50e5397e00a304dbadc76531740e89ee48','79ca1b1f6792d599d4fc680782e1f81f5923b636',339359)}
def canon(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def acquire(version,raw,claimed):
    if version not in PINS:raise ValueError('version')
    _,blob,n=PINS[version]
    if len(raw)!=n or sha(raw)!=claimed or hashlib.sha1(f'blob {n}\0'.encode()+raw).hexdigest()!=blob:
        raise ValueError('source pin')
    obj=json.loads(raw)
    if obj['licenseListVersion']!=version:raise ValueError('embedded version')
    out={}
    for row in obj['licenses']:
        k=row['licenseId']; name=row['name']; dep=row['isDeprecatedLicenseId']
        if type(k)!=str or not k or not k.isascii() or k in out or type(name)!=str or type(dep)!=bool:
            raise ValueError('row')
        out[k]=[name,dep]
    return out
@dataclass
class Bank:
    version:str
    source:str
    prefixes:tuple
    ids:tuple
    matrices:dict
    terminal:np.ndarray
    metadata:tuple
    identity:str
    structure:str
    size:int
    def lookup(self,q):
        x=np.zeros(len(self.prefixes),np.float32);x[0]=1
        for c in q:
            m=self.matrices.get(c)
            if m is None:return None
            x=m@x
        if x.sum()==0:return None
        if x.sum()!=1 or not np.all((x==0)|(x==1)):raise ValueError('nonbinary state')
        index=int(self.terminal[int(x.argmax())])
        return None if index<0 else list(self.metadata[index])
def compile_bank(version,source,rows):
    ids=tuple(sorted(rows)); prefixes={''}
    edges={}
    for k in ids:
        for i in range(len(k)):
            p=k[:i];n=k[:i+1];prefixes.add(n)
            edges[(p,k[i])]=n
    prefixes=tuple(sorted(prefixes));index={p:i for i,p in enumerate(prefixes)}
    n=len(prefixes); coords={}
    for (p,c),q in edges.items():coords.setdefault(c,([],[]));coords[c][0].append(index[q]);coords[c][1].append(index[p])
    matrices={c:csr_matrix((np.ones(len(rs),np.float32),(rs,cs)),shape=(n,n)) for c,(rs,cs) in coords.items()}
    terminal=np.full(n,-1,np.int32)
    for i,k in enumerate(ids):terminal[index[k]]=i
    meta=tuple(tuple(rows[k]) for k in ids)
    h=hashlib.sha256(canon([version,source,prefixes,ids,meta]).encode())
    actual=[];size=terminal.nbytes
    for c,m in sorted(matrices.items()):
        h.update(c.encode())
        for a in [m.indptr,m.indices,m.data]:
            h.update(a.tobytes());size+=a.nbytes; a.flags.writeable=False
        coo=m.tocoo()
        for r,col,w in zip(coo.row,coo.col,coo.data):
            if w!=1:raise ValueError('nonunit edge')
            actual.append([prefixes[int(col)],c,prefixes[int(r)]])
    h.update(terminal.tobytes());terminal.flags.writeable=False
    return Bank(version,source,prefixes,ids,matrices,terminal,meta,h.hexdigest(),
                digest([prefixes,sorted(actual),[[k,int(terminal[index[k]])] for k in ids]]),size)
def binding(bank):return [bank.version,bank.source,bank.identity]
def proposal(bank,request,query,answer):
    return dict(binding=binding(bank),request=request,query=query,answer=answer)
@dataclass(frozen=True)
class Checked:
    body:str
def check(p,bank,rows,request,query):
    if type(p)!=dict or canon(p)!=canon(proposal(bank,request,query,rows.get(query))):return None
    return Checked(canon(p))
def connect(path):
    db=sqlite3.connect(path,isolation_level=None,timeout=5)
    db.execute('PRAGMA journal_mode=WAL');db.execute('PRAGMA synchronous=FULL')
    return db
def setup(db):
    db.executescript('CREATE TABLE authority (v TEXT, source TEXT, bank TEXT); CREATE TABLE receipts(v TEXT, request TEXT, body TEXT, PRIMARY KEY(v,request));')
def advance(db,old,new):
    db.execute('BEGIN IMMEDIATE')
    try:
        a=db.execute('SELECT v,source,bank FROM authority').fetchall()
        if a!=([tuple(old)] if old else []):db.rollback();return False
        db.execute('DELETE FROM authority');db.execute('INSERT INTO authority VALUES(?,?,?)',new);db.commit();return True
    except BaseException:db.rollback();raise
def publish(db,checked,crash=None):
    p=json.loads(checked.body);v=p['binding'][0];request=p['request']
    receipt=canon(dict(proposal=p,digest=digest(p)))
    db.execute('BEGIN IMMEDIATE')
    try:
        if db.execute('SELECT v,source,bank FROM authority').fetchall()!=[tuple(p['binding'])]:
            db.rollback();return 'stale',None
        old=db.execute('SELECT body FROM receipts WHERE v=? AND request=?',(v,request)).fetchone()
        if old:
            db.rollback();return ('replay',receipt) if old[0]==receipt else ('conflict',None)
        db.execute('INSERT INTO receipts VALUES(?,?,?)',(v,request,receipt))
        if crash=='before':os._exit(71)
        db.commit()
        if crash=='after':os._exit(72)
        return 'first',receipt
    except BaseException:db.rollback();raise
