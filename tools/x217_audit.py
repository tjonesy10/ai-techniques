"""Independent SQL digest/root census and exact author receipt checks."""
import copy,hashlib,json,pathlib,sqlite3,sys,time,resource
from tools.x217_run import restore
def h(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sql_check(directory):
    records=json.loads((directory/'bindings.json').read_text());summary={}
    for seed,b in records.items():
        path=directory/f'seed-{seed}.sqlite'
        with sqlite3.connect(path) as db:
            assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
            raw,digest=db.execute('SELECT payload,digest FROM meta WHERE id=1').fetchone()
            assert h(raw)==digest==b['digest']
            meta=json.loads(raw);assert all(meta[k]==b[k] for k in ('seed','day','prefix','root'))
            rows=list(db.execute('SELECT case_id,payload,digest FROM state ORDER BY case_id'))
            pairs=[];tombstones=0
            for k,p,d in rows:
                assert h(p)==d
                pairs.append([k,d]);tombstones+=json.loads(p)['type']=='closed'
            assert h(canonical(pairs))==b['root'] and len(rows)==meta['count']==b['case_count'] and tombstones==b['tombstones']
            summary[seed]={'rows':len(rows),'tombstones':tombstones,'db_bytes':path.stat().st_size}
    return summary
def main(ref,bulk,full,compact,repeat,manifest_path,out):
    t=time.perf_counter();resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));resource.setrlimit(resource.RLIMIT_CPU,(120,120))
    m=json.loads(manifest_path.read_text());expected_raw=(ref/'expected.json').read_bytes();assert h(expected_raw)==m['reference_sha256']
    want=json.loads(expected_raw);timing={};exact={};sql={}
    for k,p in [('bulk',bulk),('full_delta',full),('compact_delta',compact),('repeat',repeat)]:
        raw=(p/'receipts.json').read_bytes();actual=json.loads(raw)
        exact[k]={'byte_exact':h(raw)==m['receipt_sha256'],'rows':len(actual),'exact_records':sum(x==y for x,y in zip(actual,want))}
        timing[k]=json.loads((p/'timing.json').read_text())
        if k!='bulk':sql[k]=sql_check(p)
    # Corrupt a copy of final DB independently, never the measured artifacts.
    b=next(iter(json.loads((compact/'bindings.json').read_text()).values()));path=compact/f"seed-{b['seed']}.sqlite"
    args=[b[k] for k in ('seed','day','prefix','root','digest')]
    source=sqlite3.connect(path);restore(source,*args)
    probes=[]
    for i,val in [(0,args[0]+1),(1,args[1]+1),(2,'0'*64),(3,'0'*64)]:
        a=list(args);a[i]=val;probes.append((None,a))
    probes.extend([('UPDATE state SET payload=? WHERE case_id=(SELECT min(case_id) FROM state)',args),('DELETE FROM state WHERE case_id=(SELECT min(case_id) FROM state)',args)])
    rejected=0
    for command,a in probes:
        db=sqlite3.connect(':memory:');source.backup(db)
        if command:
            db.execute(command,(b'{}',) if 'UPDATE' in command else ());db.commit()
        try:restore(db,*a)
        except (ValueError,AssertionError,KeyError,TypeError):rejected+=1
        db.close()
    source.close()
    cost=lambda x:timing[x]['checkpoint_written_bytes']+timing[x]['checkpoint_read_bytes']
    bulk_save=1-cost('compact_delta')/cost('bulk');delta_save=1-cost('compact_delta')/cost('full_delta')
    gates={'exact':all(x['byte_exact'] and x['rows']==len(want)==x['exact_records'] for x in exact.values()),'restore':all(timing[k]['daily_checkpoints']==112 for k in ('full_delta','compact_delta','repeat')) and sql['compact_delta']==sql['repeat'],'resource':bulk_save>=.25 and delta_save>=.10,'controls':rejected==6 and (compact/'receipts.json').read_bytes()==(repeat/'receipts.json').read_bytes()}
    obj={'gates':gates,'gate_pass':all(gates.values()),'comparison':exact,'sql_final_census':sql,'timing':timing,'logical_savings_vs_bulk':bulk_save,'logical_savings_vs_full_delta':delta_save,'controls_rejected':rejected,'audit_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    out.write_text(json.dumps(obj,indent=2)+'\n');print(json.dumps(obj,indent=2))
if __name__=='__main__':main(*map(pathlib.Path,sys.argv[1:]))
