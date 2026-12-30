"""X511: shared exact aggregates over a transactionally maintained change journal."""
import hashlib
import itertools
import json
import random
import resource
import sqlite3
import sys
import time
from pathlib import Path

SEEDS = range(511001, 511025)
GROUPS, ROWS, LINES, STAGES = 32, 128, 64, 12

def compact(data):
    return json.dumps(data, separators=(',', ':')).encode()

def digest(data):
    return hashlib.sha256(compact(data)).hexdigest()

def fixture(seed):
    rng = random.Random(seed)
    rows = [(g*ROWS+i, g, rng.randint(-1000,10000), 1, 1)
            for g in range(GROUPS) for i in range(ROWS)]
    reports = [(i, i//2, 1) for i in range(LINES)]
    group = rng.randrange(GROUPS)
    other = (group+1) % GROUPS
    ident = group*ROWS
    edits = [
        [],
        [('rev', ident)],
        [('amount', ident, 37)],
        [('access', ident, 0)],
        [('access', ident, 1)],
        [('move', ident, other)],
        [('selector', group*2, other)],
        [('insert', GROUPS*ROWS, group, 29)],
        [('delete', group*ROWS+1)],
        [('amount', g*ROWS+2, 19) for g in rng.sample(range(GROUPS),8)],
        [('rev', g*ROWS+3) for g in range(GROUPS)],
        [],
    ]
    return rows,reports,edits

TRIGGERS = """
CREATE TABLE journal(seq INTEGER PRIMARY KEY AUTOINCREMENT, ident INTEGER NOT NULL,
    old_group INTEGER, new_group INTEGER);
CREATE TRIGGER changed AFTER UPDATE ON entries BEGIN
 INSERT INTO journal(ident,old_group,new_group) VALUES(old.ident,old.grp,new.grp);
END;
CREATE TRIGGER added AFTER INSERT ON entries BEGIN
 INSERT INTO journal(ident,old_group,new_group) VALUES(new.ident,NULL,new.grp);
END;
CREATE TRIGGER removed AFTER DELETE ON entries BEGIN
 INSERT INTO journal(ident,old_group,new_group) VALUES(old.ident,old.grp,NULL);
END;
"""
def setup(rows,reports,journal):
    db=sqlite3.connect(':memory:')
    db.executescript("""
      CREATE TABLE entries(ident INTEGER PRIMARY KEY,grp INTEGER NOT NULL,
          amount INTEGER NOT NULL,rev INTEGER NOT NULL,access INTEGER NOT NULL);
      CREATE INDEX group_rows ON entries(grp,ident);
      CREATE TABLE reports(line INTEGER PRIMARY KEY,grp INTEGER NOT NULL,rev INTEGER NOT NULL);
    """)
    with db:
        db.executemany('INSERT INTO entries VALUES(?,?,?,?,?)',rows)
        db.executemany('INSERT INTO reports VALUES(?,?,?)',reports)
    if journal:
        db.executescript(TRIGGERS)
    return db

def apply(db, edits):
    with db:
        for kind, ident, *args in edits:
            if kind=='rev':
                db.execute('UPDATE entries SET rev=rev+1 WHERE ident=?',(ident,))
            elif kind=='amount':
                db.execute('UPDATE entries SET amount=amount+?,rev=rev+1 WHERE ident=?',(*args,ident))
            elif kind in ('access','move'):
                field='access' if kind=='access' else 'grp'
                db.execute(f'UPDATE entries SET {field}=?,rev=rev+1 WHERE ident=?',(*args,ident))
            elif kind=='selector':
                db.execute('UPDATE reports SET grp=?,rev=rev+1 WHERE line=?',(*args,ident))
            elif kind=='insert':
                db.execute('INSERT INTO entries VALUES(?,?,?,1,1)',(ident,*args))
            elif kind=='delete':
                db.execute('DELETE FROM entries WHERE ident=?',(ident,))
            else:
                raise ValueError(kind)

def summarize(rows):
    ordered = sorted(row[2] for row in rows)
    value = [len(rows),sum(ordered),ordered[(len(rows)-1)//2]] if rows and all(row[4] for row in rows) else None
    return [digest(rows),value]

def full(db):
    rows=db.execute('SELECT ident,grp,amount,rev,access FROM entries ORDER BY grp,ident').fetchall()
    groups={g:summarize(list(rs)) for g,rs in itertools.groupby(rows,key=lambda row:row[1])}
    return {g:groups.get(g,summarize([])) for g in range(GROUPS)},len(rows)

def selected(db, groups):
    out, reads={},0
    for g in sorted(groups):
        rows=db.execute('SELECT ident,grp,amount,rev,access FROM entries WHERE grp=? ORDER BY ident',(g,)).fetchall()
        reads+=len(rows)
        out[g]=summarize(rows)
    return out,reads

def issue(db, cursor, seed, stage):
    end=db.execute('SELECT COALESCE(MAX(seq),0) FROM journal').fetchone()[0]
    events=db.execute('SELECT seq,ident,old_group,new_group FROM journal WHERE seq>? AND seq<=? ORDER BY seq',(cursor,end)).fetchall()
    package=[seed,stage,cursor,end,events]
    return package,digest(package)

def accept(package, authority_digest, cursor, seed, stage):
    if not isinstance(package,list) or len(package)!=5:
        raise ValueError('shape')
    s,t,begin,end,events=package
    if (s,t,begin)!=(seed,stage,cursor) or not isinstance(end,int) or end<begin or end-begin!=len(events):
        raise ValueError('boundary')
    if digest(package)!=authority_digest:
        raise ValueError('digest')
    dirty=set()
    for seq,(event,ident,old,new) in enumerate(events,begin+1):
        if event!=seq or not isinstance(ident,int) or ident<0 or (old is None and new is None):
            raise ValueError('event')
        for group in (old,new):
            if group is not None:
                if not isinstance(group,int) or not 0<=group<GROUPS:
                    raise ValueError('group')
                dirty.add(group)
    return dirty,end

def evaluate(arm):
    start=time.process_time()
    measurements={str(s):dict(cpu=0.,source_rows=0,event_rows=0,groups=0) for s in range(STAGES)}
    receipts=[]; batches=[]; cache_max=journal_max=0
    for seed in SEEDS:
        initial, reports, edits=fixture(seed)
        db=setup(initial,reports,arm=='journal')
        cursor=0
        cache={}
        for stage, operations in enumerate(edits):
            t=time.process_time()
            apply(db,operations)
            db.execute('BEGIN')
            event_count=0
            if arm=='journal':
                package,tag=issue(db,cursor,seed,stage)
                dirty,cursor=accept(package,tag,cursor,seed,stage)
                event_count=len(package[-1])
                batches.append([package,tag])
            else:
                dirty=set(range(GROUPS))
            if not cache or len(dirty)>=GROUPS//2:
                cache,reads=full(db)
                recalculated=GROUPS
            else:
                updates,reads=selected(db,dirty)
                cache.update(updates)
                recalculated=len(dirty)
            selectors=db.execute('SELECT line,grp,rev FROM reports ORDER BY line').fetchall()
            for line,group,rev in selectors:
                receipts.append([seed,stage,line,group,rev,*cache[group]])
            db.commit()
            m=measurements[str(stage)]
            m['source_rows']+=reads
            m['event_rows']+=event_count
            m['groups']+=recalculated
            m['cpu']+=time.process_time()-t
        if arm=='journal':
            cache_max=max(cache_max,len(compact(cache)))
            journal_max=max(journal_max,len(compact(db.execute('SELECT * FROM journal ORDER BY seq').fetchall())))
        db.close()
    return receipts,batches,dict(cpu_seconds=time.process_time()-start,stages=measurements,
        source_rows=sum(m['source_rows'] for m in measurements.values()),
        event_rows=sum(m['event_rows'] for m in measurements.values()),
        recalculated_groups=sum(m['groups'] for m in measurements.values()),
        max_final_serialized_cache_bytes=cache_max,max_final_serialized_journal_bytes=journal_max)

def main(folder):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    timing={}
    for arm in ('direct','journal'):
        rows,batches,m=evaluate(arm)
        timing[arm]=m
        (folder/f'{arm}.jsonl').write_bytes(b'\n'.join(map(compact,rows))+b'\n')
        if batches:
            (folder/'journal-batches.jsonl').write_bytes(b'\n'.join(map(compact,batches))+b'\n')
    timing['rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    (folder/'timing.json').write_text(json.dumps(timing,indent=2)+'\n')

if __name__=='__main__':
    main(sys.argv[1])
