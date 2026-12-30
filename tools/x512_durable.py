"""File-backed atomic aggregate refresh, with real interrupted transactions."""
import json
import os
import resource
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

from tools.x511_journal import fixture, apply, full, selected, issue, accept, compact, TRIGGERS, GROUPS

SEEDS = range(512001, 512013)
DIRTY = """
CREATE TABLE dirty(grp INTEGER PRIMARY KEY);
CREATE TRIGGER dirty_update AFTER UPDATE ON entries BEGIN
 INSERT OR IGNORE INTO dirty VALUES(old.grp);
 INSERT OR IGNORE INTO dirty VALUES(new.grp);
END;
CREATE TRIGGER dirty_insert AFTER INSERT ON entries BEGIN
 INSERT OR IGNORE INTO dirty VALUES(new.grp);
END;
CREATE TRIGGER dirty_delete AFTER DELETE ON entries BEGIN
 INSERT OR IGNORE INTO dirty VALUES(old.grp);
END;
"""

def connect(path):
    db = sqlite3.connect(path)
    db.execute("PRAGMA synchronous=FULL")
    return db

def setup(path, seed, arm):
    rows, reports, _ = fixture(seed)
    db = connect(path)
    db.executescript("""
      CREATE TABLE entries(ident INTEGER PRIMARY KEY,grp INTEGER NOT NULL,
          amount INTEGER NOT NULL,rev INTEGER NOT NULL,access INTEGER NOT NULL);
      CREATE INDEX group_rows ON entries(grp,ident);
      CREATE TABLE reports(line INTEGER PRIMARY KEY,grp INTEGER NOT NULL,rev INTEGER NOT NULL);
      CREATE TABLE receipts(stage INTEGER PRIMARY KEY,payload TEXT NOT NULL);
    """)
    with db:
        db.executemany('INSERT INTO entries VALUES(?,?,?,?,?)', rows)
        db.executemany('INSERT INTO reports VALUES(?,?,?)', reports)
    if arm != 'direct':
        db.executescript("CREATE TABLE cache(grp INTEGER PRIMARY KEY,payload TEXT NOT NULL);"
                         "CREATE TABLE frontier(cursor INTEGER NOT NULL);INSERT INTO frontier VALUES(0);")
        db.executescript(TRIGGERS if arm == 'journal' else DIRTY)
    db.close()

def refresh(path, arm, seed, stage, crash=None):
    db = connect(path)
    db.execute('BEGIN IMMEDIATE')
    historical = db.execute('SELECT payload FROM receipts WHERE stage=?', (stage,)).fetchone()
    if historical:
        db.commit()
        db.close()
        return json.loads(historical[0]), 0, 0, True
    dirty, n, end = set(range(GROUPS)), 0, None
    if arm == 'journal':
        cursor = db.execute('SELECT cursor FROM frontier').fetchone()[0]
        package, tag = issue(db, cursor, seed, stage)
        dirty, end = accept(package, tag, cursor, seed, stage)
        n = len(package[-1])
    elif arm == 'dirty':
        dirty = {r[0] for r in db.execute('SELECT grp FROM dirty')}
        n = len(dirty)
    if arm == 'direct':
        cache, reads = full(db)
    else:
        cache = {g: json.loads(p) for g, p in db.execute('SELECT * FROM cache')}
        if not cache or len(dirty) >= GROUPS//2:
            updates, reads = full(db)
        else:
            updates, reads = selected(db, dirty)
        cache.update(updates)
        db.executemany('INSERT OR REPLACE INTO cache VALUES(?,?)',
                       [(g, compact(v).decode()) for g, v in updates.items()])
    if crash == 'cache':
        os._exit(71)
    if arm == 'journal':
        db.execute('UPDATE frontier SET cursor=?', (end,))
    elif arm == 'dirty':
        db.execute('DELETE FROM dirty')
    if crash == 'ack':
        os._exit(72)
    rows = [[seed, stage, i, g, r, *cache[g]]
            for i, g, r in db.execute('SELECT * FROM reports ORDER BY line')]
    db.execute('INSERT INTO receipts VALUES(?,?)', (stage, compact(rows).decode()))
    db.commit()
    if crash == 'commit':
        os._exit(73)
    db.close()
    return rows, reads, n, False

def state(path, arm):
    db = connect(path)
    result = {}
    for table in ('cache', 'frontier', 'receipts', 'entries', 'reports',
                  'journal' if arm == 'journal' else 'dirty'):
        result[table] = db.execute(f'SELECT * FROM {table} ORDER BY 1').fetchall()
    db.close()
    return result

def mutate(path, edits):
    db = connect(path)
    apply(db, edits)
    db.close()

def extra(ops, stage):
    return [('rev', ops[0][1])] if stage in (3,5) else []

def abrupt(path, arm, seed, stage, point):
    pid = os.fork()
    if pid == 0:
        try:
            refresh(path, arm, seed, stage, point)
        except BaseException:
            os._exit(99)
        os._exit(98)
    _, status = os.waitpid(pid, 0)
    return os.waitstatus_to_exitcode(status)

def evaluate(arm, crash=False):
    start, wall = time.process_time(), time.monotonic()
    child = resource.getrusage(resource.RUSAGE_CHILDREN)
    receipts, checks = [], []
    reads = invalidation = peak = retained = 0
    with tempfile.TemporaryDirectory(prefix='x512-') as root:
        for seed in SEEDS:
            path = Path(root)/f'{seed}.sqlite'
            setup(path, seed, arm)
            _, _, stages = fixture(seed)
            for stage, ops in enumerate(stages):
                mutate(path, ops)
                additions = extra(ops, stage)
                point = {3:'cache',5:'ack',10:'commit'}.get(stage) if crash else None
                if point:
                    before = state(path, arm)
                    if stage == 3:
                        db = connect(path)
                        db.execute('BEGIN IMMEDIATE')
                        db.execute('UPDATE entries SET rev=rev+1 WHERE ident=?', (ops[0][1],))
                        db.rollback()
                        db.close()
                        checks.append([seed,stage,'source_rollback',state(path,arm)==before])
                    code = abrupt(path, arm, seed, stage, point)
                    after = state(path, arm)
                    checks.append([seed,stage,'exit',code=={'cache':71,'ack':72,'commit':73}[point]])
                    if point != 'commit':
                        checks.append([seed,stage,'precommit',before==after])
                        mutate(path, additions)
                    else:
                        checks.append([seed,stage,'committed',len(after['receipts'])==len(before['receipts'])+1])
                else:
                    mutate(path, additions)
                rows, r, n, historical = refresh(path, arm, seed, stage)
                if point == 'commit':
                    current = state(path, arm)
                    checks.append([seed,stage,'idempotent',historical and current==after])
                else:
                    assert not historical
                receipts.extend(rows)
                reads += r
                invalidation += n
                peak = max(peak, path.stat().st_size)
            if arm != 'direct':
                db = connect(path)
                retained = max(retained, db.execute('SELECT COUNT(*) FROM '+('journal' if arm=='journal' else 'dirty')).fetchone()[0])
                db.close()
            path.unlink()
    after_child = resource.getrusage(resource.RUSAGE_CHILDREN)
    return receipts, checks, dict(cpu=time.process_time()-start,wall=time.monotonic()-wall,
        child_cpu=(after_child.ru_utime-child.ru_utime)+(after_child.ru_stime-child.ru_stime),
        source_rows=reads,invalidation_rows_read=invalidation,peak_main_db_bytes=peak,
        max_final_invalidation_rows=retained)

def main(folder, mode):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    timing={}
    for arm in (('journal','dirty') if mode=='crash' else ('direct','journal','dirty')):
        rows, checks, m = evaluate(arm, mode=='crash')
        timing[arm]=m
        (folder/f'{arm}.jsonl').write_bytes(b'\n'.join(map(compact,rows))+b'\n')
        (folder/f'{arm}-checks.json').write_text(json.dumps(checks)+'\n')
    timing['rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    (folder/'timing.json').write_text(json.dumps(timing,indent=2)+'\n')

if __name__=='__main__':
    main(*sys.argv[1:])
