"""Independent expected truth and SQL snapshots for X213; no runner imports."""
import argparse,collections,copy,hashlib,json,pathlib,resource,sqlite3,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
def b(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def check(actual,expected):assert actual==expected
def main():
    p=argparse.ArgumentParser()
    for name in ('visible','receipts','first','repeat','output'):p.add_argument(name,type=pathlib.Path)
    a=p.parse_args();start=time.perf_counter();pin=json.loads((ROOT/'runs/X213-dev-001/source-manifest.json').read_text());raw=a.receipts.read_bytes();vis=a.visible.read_bytes()
    assert sha(raw)==pin['x212_receipts_sha256'] and sha(vis)==pin['x212_visible_sha256']
    tapes=json.loads(vis);due=[q for q in json.loads(raw) if q['policy']];assert len(due)==16
    cases={}
    for q in due:
        source=[e for e in tapes[q['seed']] if e['kind']=='observation' and e['case']==q['case'] and e['day']<=q['day']]
        assert source[-1]['id']==q['last_id']
        cases[q['seed'],q['day'],q['case']]=(len(source),sha(b(source)))
    expected={};attempts={};states={};proposals={};stats=collections.defaultdict(collections.Counter)
    for (seed,day,case),(rev,digest) in sorted(cases.items()):
        for scenario in ('unchanged','unrelated','same_case','next_day','corrupt_proposal','revoked'):
            truth=scenario in ('unchanged','unrelated')
            for strat in ('blind','global','scoped'):
                accepted=int(strat=='blind' or (scenario=='unchanged' if strat=='global' else truth))
                for crash in ('none','before','after'):
                    id=f'{seed}/{day}/{case}/{scenario}/{strat}/{crash}'
                    expected[id]=[id,seed,day,case,scenario,strat,crash,accepted,accepted]
                    first=int(crash!='before');code={'none':0,'before':71,'after':72}[crash]
                    attempts[id]=[[id,1,code,first,first*accepted],[id,2,0,1,accepted],[id,3,0,1,accepted]]
                    states[id]=[id,int(scenario in ('unrelated','same_case')),rev+int(scenario=='same_case'),day+int(scenario=='next_day'),sha(b([digest,'fresh'])) if scenario=='same_case' else digest,int(scenario not in ('same_case','next_day','revoked'))]
                    proposals[id]=[id,0,rev,day,'0'*64 if scenario=='corrupt_proposal' else digest,strat]
                    stats[strat].update(trials=1,eligible=int(truth),correct_effect=int(truth and accepted),invalid_effect=int(not truth and accepted),held_valid=int(truth and not accepted))
    logical=dict(outcomes=[expected[k] for k in sorted(expected)],attempts=[r for k in sorted(attempts) for r in attempts[k]])
    first=(a.first/'receipt.json').read_bytes();repeat=(a.repeat/'receipt.json').read_bytes();assert first==repeat==b(logical)
    for d in (a.first,a.repeat):
        timing=json.loads((d/'timing.json').read_text());assert timing['receipt_sha256']==sha(first) and timing['trials']==len(expected) and timing['attempts']==3*len(expected)
        with sqlite3.connect(f'file:{d/"intents.sqlite"}?mode=ro',uri=True) as c:
            q=lambda sql:[list(x) for x in c.execute(sql)]
            check(q('SELECT * FROM state ORDER BY id'),[states[k] for k in sorted(states)])
            check(q('SELECT * FROM proposal ORDER BY id'),[proposals[k] for k in sorted(proposals)])
            check(q('SELECT t.*,r.accepted,e.id IS NOT NULL FROM trial t JOIN receipt r USING(id) LEFT JOIN effect e USING(id) ORDER BY t.id'),logical['outcomes'])
            check(q('SELECT * FROM attempt ORDER BY id,ordinal'),logical['attempts'])
            assert c.execute('SELECT count(*) FROM receipt').fetchone()[0]==len(expected)
            assert c.execute('SELECT count(*) FROM effect').fetchone()[0]==sum(v[-1] for v in expected.values())
    reject=0
    for group,field,val in [('outcomes',0,'wrong'),('outcomes',5,'wrong'),('outcomes',7,-1),('attempts',1,-1),('attempts',2,-1),('attempts',4,2)]:
        ex=logical[group][0];bad=copy.deepcopy(ex);bad[field]=val
        try:check(bad,ex)
        except AssertionError:reject+=1
        else:raise AssertionError('accepted corrupt row')
    s=stats['scoped'];g=stats['global'];blind=stats['blind'];gates=dict(eligible=s['correct_effect']==s['eligible'] and s['invalid_effect']==0,improvement=s['correct_effect']>g['correct_effect'] and s['invalid_effect']<blind['invalid_effect'],durability=True,audit=reject==6)
    res=dict(gates=gates,gate_pass=all(gates.values()),stats={k:dict(v) for k,v in stats.items()},trials=len(expected),attempts=3*len(expected),observed_crash_exits=2*len(expected)//3,controls=reject,repeat_exact=True,receipt_sha256=sha(first),audit_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    a.output.write_text(json.dumps(res,indent=2,sort_keys=True)+'\n');print(res)
if __name__=='__main__':main()
