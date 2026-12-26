"""Exercise the read-only workbench through API and actual CLI."""
import argparse,hashlib,json,resource,shutil,sqlite3,subprocess,sys,time
from contextlib import closing
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from runtime import evidence_workbench as w
PIN='5cbe2e42f6efd8ad1aeb5dcde6183b1dc67e13f5dc715e224fc78085b0838c05'
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(path,prior,out):
    assert hashfile(prior)==PIN;before=hashfile(path);out.mkdir(exist_ok=False,parents=True)
    start=time.perf_counter()
    with closing(w.connect(path)) as db:
        cases=[c for c, in db.execute('SELECT case_id FROM cases ORDER BY case_id')]
        queries=[(c,None,None) for c in cases]+[tuple(r) for r in db.execute('SELECT case_id,goal,revision FROM snapshots ORDER BY case_id,goal,revision')]
        t=time.perf_counter();direct=[w.source(db,*q) for q in queries];direct_s=time.perf_counter()-t
        t=time.perf_counter();events=[]
        for seq,eid,address,outcome,replayed in db.execute('SELECT * FROM journal ORDER BY seq'):
            if not replayed and outcome in ('observed-verified','observed-unavailable'):
                core=json.loads(w.blob(db,address))['core'];events.append((core['case'],core['goal'],core['revision'],core['claim'],core['expected'],core['observed'],int(outcome=='observed-verified')))
        setup=time.perf_counter()-t;t=time.perf_counter();scans=[]
        for c,g,r in queries:
            matches=[row for row in events if row[0]==c and (g is None or row[1:3]==(g,r))]
            scans.append(w.material(db,matches[-1] if matches else None))
        scan_s=time.perf_counter()-t;assert scans==direct
        histories={c:w.history(db,c) for c in cases};inbox=w.inbox(db)
        published=next(r for r in inbox['cases'] if r['state']=='published');case=published['case']
        details=w.detail(db,case)
        invalid={'unknown':w.source(db,'unknown'),'scope':w.source(db,case,9999,9999)}
        assert all(x['state']=='unknown-scope' for x in invalid.values())
    cli={}
    with closing(w.connect(path)) as db:source_expected=w.source(db,case)
    for cmd,expected in [('summary',inbox['counts']),('inbox',inbox),('case',details),('history',histories[case]),('source',source_expected)]:
        args=[sys.executable,'-m','runtime.evidence_workbench',str(path),cmd]+([case] if cmd in ('case','history','source') else [])
        response=subprocess.check_output(args,text=True);observed=json.loads(response);assert observed==expected;cli[cmd]=True
    # Actual opt-in text CLI must return the exact raw bytes for UTF-8 source.
    response=json.loads(subprocess.check_output([sys.executable,'-m','runtime.evidence_workbench',str(path),'source',case,'--text'],text=True))
    cli['text']=w.digest(response['evidence_text'].encode())==response['evidence_byte_hash'] and w.digest(response['claim_text'].encode())==response['claim_byte_hash']
    controls={}
    for mode in ('delete','mutate'):
        cp=out/(mode+'.db');shutil.copyfile(path,cp)
        with sqlite3.connect(cp) as db:
            if mode=='delete':db.execute('DELETE FROM objects WHERE digest=?',(details['expected_hash'],))
            else:db.execute('UPDATE objects SET data=? WHERE digest=?',(b'corrupt',details['expected_hash']))
        with closing(w.connect(cp)) as db:
            c=w.detail(db,case);src=w.source(db,case,text=True)
            controls[mode]=c['state']=='archive-corrupt' and c['publication'] is None and src['state']=='archive-corrupt' and 'evidence_text' not in src
    assert hashfile(path)==before
    receipt={'queries':queries,'direct':direct,'histories':histories,'inbox':inbox,'case_detail':details,'invalid':invalid,'cli':cli,'controls':controls,'source_hash':before,'scan_rows':len(events)*len(queries)}
    (out/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,separators=(',',':'))+'\n')
    (out/'timing.json').write_text(json.dumps({'direct_s':direct_s,'scan_s':scan_s,'scan_setup_s':setup,'wall_s':time.perf_counter()-start,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('db',type=Path);p.add_argument('receipt',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.db,a.receipt,a.out)
