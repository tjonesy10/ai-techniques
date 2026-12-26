"""Independent read-side oracle from original annotated bytes and verified X131 event archive."""
import argparse,hashlib,json,resource,time
from collections import Counter
from pathlib import Path
from source_byte_archive_audit import archive,source_material
from evidence_review_board_audit import verified_json,source
PIN='5cbe2e42f6efd8ad1aeb5dcde6183b1dc67e13f5dc715e224fc78085b0838c05'
def sha(b):return hashlib.sha256(b).hexdigest()
def audit(db,prior,prep,scores,out,repeat):
    st=time.perf_counter();prior_raw=prior.read_bytes();assert sha(prior_raw)==PIN;parent=json.loads(prior_raw);tables=parent['tables'];o,j=archive(db)
    p=verified_json(prep,'prepared');s=verified_json(scores,'scores');f=source(p,s);raw=source_material(p)
    blob=(out/'receipt.json').read_bytes();assert blob==(repeat/'receipt.json').read_bytes();r=json.loads(blob)
    assert r['source_hash']==sha(db.read_bytes());now={z[0]:z[1:3] for z in tables['cases']};source_rows={};detail_rows={}
    proposals={tuple(z[:4]):z[4:] for z in tables['proposals']};reviews={tuple(z[:4]):z[4:] for z in tables['reviews']};pubs={tuple(z[:4]):z[4:] for z in tables['publications']}
    for c,g,rev,claim,expected,observed,available in tables['snapshots']:
        x=f[c,rev];cb,eb,pr=raw[c,expected]
        assert x['g']==g and sha(cb)==claim and sha(eb)==expected and available==x['available']
        assert o[claim]==cb
        if available:assert o[expected]==eb and observed==expected
        else:assert observed==x['observed']
        z=dict(case=c,goal=g,revision=rev,historical=now[c]!=[g,rev],claim_hash=claim,expected_hash=expected,observed_hash=observed,available=bool(available),state='verified' if available else 'source-unavailable',claim_byte_hash=claim,evidence_byte_hash=expected if available else None)
        source_rows[c,g,rev]=z
        key=c,g,rev,expected;p=proposals.get(key);v=reviews.get(key);pub=pubs.get(key)
        if not available:assert p is None and v is None and pub is None
        state=z['state'] if not available else 'published' if pub else 'unreviewed' if v is None else 'insufficient' if v[1]==2 else 'reviewed'
        detail_rows[c,g,rev]=z|{'state':state,'proposal':None if p is None else dict(zip(('model','receipt','verdict','confidence'),p)),'review':None if v is None else {'reviewer':v[2],'verdict':v[1]},'publication':pub[0] if pub else None}
    assert len(r['queries'])==len(now)+len(source_rows)
    expected_queries=[[c,None,None] for c in sorted(now)]+[list(k) for k in sorted(source_rows)]
    assert r['queries']==expected_queries
    for (c,g,rev),actual in zip(r['queries'],r['direct']):
        k=(c,*now[c]) if g is None else (c,g,rev);assert actual==source_rows[k]
    for c,rows in r['histories'].items():assert rows==[detail_rows[k] for k in sorted(detail_rows) if k[0]==c]
    assert set(r['histories'])==set(now)
    current=[detail_rows[c,*now[c]] for c in sorted(now)];states={z['case']:z['state'] for z in current}
    expected={'counts':dict(Counter(states.values())),'cases':[{k:z[k] for k in ('case','goal','revision','state')} for z in current],'tickets':[],'source_requests':[]}
    for ticket,c,g,rev,x,group,status,y in tables['tickets']:
        if status in ('pending','stale'):expected['tickets'].append(dict(ticket=ticket,case=c,goal=g,revision=rev,group=group,status=status,historical=now[c]!=[g,rev]))
    for c,g,rev,x in tables['requests']:
        if now[c]==[g,rev] and states[c]=='source-unavailable':expected['source_requests'].append(dict(case=c,goal=g,revision=rev,expected_hash=x))
    assert r['inbox']==expected
    case=r['case_detail']['case'];g,rev=now[case];obs=[]
    for seq,eid,address,result,replayed in j:
        z=json.loads(o[address]);e=z['core']
        if e['op']=='observe' and (e['case'],e['goal'],e['revision'])==(case,g,rev):obs.append({'seq':seq,'outcome':result,'source':z['provenance'],'observed_hash':z['evidence_blob']})
    assert r['case_detail']==detail_rows[case,g,rev]|{'observations':obs}
    assert r['invalid']=={'unknown':{'state':'unknown-scope'},'scope':{'state':'unknown-scope'}} and all(r['cli'].values()) and all(r['controls'].values())
    times=json.load(open(out/'timing.json'));repeat_times=json.load(open(repeat/'timing.json'))
    gates={'scoped_queries':True,'history_inbox':True,'cli':True,'corruptions':True,'no_writes':True,'direct_time':times['direct_s']<=.5*times['scan_s']}
    summary=dict(queries=len(r['queries']),history_cases=len(r['histories']),counts=expected['counts'],stale_tickets=len(expected['tickets']),current_requests=len(expected['source_requests']),scan_rows=r['scan_rows'],cli=r['cli'],controls=r['controls'],gates=gates,timing=times,repeat_timing=repeat_times,audit_s=time.perf_counter()-st,audit_peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('db',type=Path);a.add_argument('prior',type=Path);a.add_argument('prep',type=Path);a.add_argument('scores',type=Path);a.add_argument('out',type=Path);a.add_argument('repeat',type=Path);z=a.parse_args();audit(z.db,z.prior,z.prep,z.scores,z.out,z.repeat)
