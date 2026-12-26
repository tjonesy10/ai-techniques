"""Independent byte/address, provenance, journal, authority and physical archive audit."""
import argparse,copy,hashlib,json,resource,sqlite3,time
from collections import Counter
from pathlib import Path
from evidence_review_board_audit import verified_json,source,priorities,hashstr,sql_tables
from async_review_audit import Authority,plan

def sha(b):return hashlib.sha256(b).hexdigest()
def connect(path):return sqlite3.connect(path)
def archive(path):
    with connect(path) as db:
        objects={d:b for d,b in db.execute('SELECT digest,data FROM objects')}
        assert all(sha(b)==d for d,b in objects.items())
        journal=[list(r) for r in db.execute('SELECT * FROM journal ORDER BY seq')]
        assert [x[0] for x in journal]==list(range(1,len(journal)+1))
    return objects,journal
def source_material(prep):
    raw={}
    for group in prep['groups']['test']:
        if group[0]['family']=='availability-control':continue
        r=group[0];c=hashstr(json.dumps([r['page'],r['case_id'],r['claim']],ensure_ascii=False,separators=(',',':')))
        for r in group:
            raw[c,r['expected_hash']]=(r['claim'].encode(),r['evidence'].encode(),str(r['unique_id'])+':'+str(r['wiki_revision_id']))
    return raw
def inspect(path,receipt,fixture,raw,pri):
    objects,journal=archive(path);manifest={'objects':[[d,len(objects[d])] for d in sorted(objects)],'journal':journal}
    assert manifest==receipt['archive'];a=Authority();seen={};stats=Counter();stage=1;logical=Counter();raw_ids=set();env_ids=set()
    def finish(s):
        state=a.board.projection();assert state==receipt['stage_states'][str(s)]
        chosen,cap=plan(fixture,s,1,pri);assert a.order[s]==chosen and receipt['plans'][str(s)]==[x[0] for x in chosen] and a.budgets[s]==[cap,cap,1]
    for seq,eid,address,outcome,replayed in journal:
        envelope=objects[address];env=json.loads(envelope);e=env['core'];op=e['op'];env_ids.add(address);logical['envelope_inline']+=len(envelope)
        claim,evidence=env['claim_blob'],env['evidence_blob']
        for x in (claim,evidence):
            if x is not None:logical['raw_inline']+=len(objects[x]);raw_ids.add(x)
        if op=='observe':
            c,r=e['case'],e['revision'];f=fixture[c,r];cb,eb,pr=raw[c,e['expected']]
            assert claim==e['claim']==f['claim'] and objects[claim]==cb and evidence==e['observed']
            actual=None if evidence is None else objects[evidence];initial=None if f['observed'] is None else eb if f['observed']==f['expected'] else eb+b'!'
            assert actual==initial or f['recover'] and actual==eb
            assert env['provenance']==pr or eid in seen and env['provenance']==pr+'-different'
            if r==2 and stage==1:finish(1);stage=2
        else:
            assert claim is None and evidence is None and env['provenance'] is None
        if eid in seen:
            old,answer=seen[eid];result=(answer,1) if old==address else ('event-conflict',0)
        else:
            if op=='configure':
                _,cap=plan(fixture,e['stage'],1,pri);assert e['cap']==cap and e['required']==1
            else:
                c,r=e['case'],e['revision'];f=fixture[c,r]
                assert e['goal']==f['g'] and e['expected']==f['expected']
                if op=='propose':assert (e['verdict'],e['confidence'])==(f['p'],f['q'])
                if op=='result':
                    assert e['verdict']==f['y']
                    if a.tickets[e['ticket']][5]=='pending':assert (r==1 and stage==2)==(r==1 and int(c,16)%4==0)
            answer='invalid-op' if op=='publish' else a.apply(e)
            result=(answer,0);seen[eid]=(address,answer);a.board.events[eid]=(address,answer)
        assert result==(outcome,replayed)
        stats['attempts']+=1
        if replayed:stats['replay']+=1
        else:stats[outcome]+=1
    finish(2);assert a.tables()==receipt['tables']==sql_tables(path,receipt['tables'])
    assert len(a.tickets)==156 and sum(b[1] for b in a.budgets.values())==156
    assert stats['event-conflict']==2 and stats['invalid-op']==4
    assert stats['stale-result']==sum(1 for c,g in a.order[1] if int(c,16)%4==0)
    for (c,g,r),(x,y) in a.board.pub.items():assert fixture[c,r]['available'] and y==fixture[c,r]['y'] and y!=2
    logical['raw_distinct']=sum(len(objects[x]) for x in raw_ids);logical['envelope_distinct']=sum(len(objects[x]) for x in env_ids)
    assert dict(logical)==receipt['storage_logical'] and set(objects)==raw_ids|env_ids
    return {'logical':dict(logical),'stats':dict(stats),'correct_historical':len(a.board.pub),'current_publications':sum(row[-1]=='published' for row in a.board.projection()),'objects':len(objects)}
def check_storage(out):
    objects,journal=archive(out/'archive.db');other,js=archive(out/'archive-only.db');assert objects==other and journal==js
    with connect(out/'inline.db') as db:
        rows=db.execute('SELECT * FROM journal ORDER BY seq').fetchall();assert len(rows)==len(journal)
        for row,(seq,eid,dig,result,replay) in zip(rows,journal):
            env=objects[dig];z=json.loads(env);c=z['claim_blob'];e=z['evidence_blob']
            assert row==(seq,eid,result,replay,env,objects[c] if c else None,objects[e] if e else None)
def crash_check(out,rows):
    assert len(rows)==12
    for r in rows:
        op,point,n=r['op'],r['fault'],r['n'];assert r['exit']==(73 if point=='before' else 74)
        path=out/f'crash-{op}-{point}-{n}.db';o,j=archive(path)
        assert r['final']=={'objects':[[d,len(o[d])] for d in sorted(o)],'journal':j}
        assert r['first']['replay']==(point=='after') and r['again']['replay']
        assert r['first']['outcome']==r['again']['outcome']=={'observe':'observed-verified','assign':'assigned','result':'published'}[op]
        assert len(r['final']['journal'])-len(r['before']['journal'])==2
        assert sum(row[1]=='step' and row[4]==0 for row in j)==1
        assert sql_tables(path,r['tables'])==r['tables']
        assert len(r['tables']['publications'])==int(op=='result')
        assert len(r['tables']['tickets'])==int(op!='observe')
        assert any(b==b'example claim' for b in o.values()) and any(b==b'example evidence' for b in o.values())
    return len(rows)
def audit(prep,scores,out,repeat):
    start=time.perf_counter();p=verified_json(prep,'prepared');s=verified_json(scores,'scores');f=source(p,s);raw=source_material(p);pri=priorities(s['fp32']['rows']['cal'])
    receipt=json.loads((out/'receipt.json').read_text());assert (out/'receipt.json').read_bytes()==(repeat/'receipt.json').read_bytes()
    result=inspect(out/'archive.db',receipt,f,raw,pri)
    for root in (out,repeat):
        assert archive(root/'archive.db')==archive(root/'restored.db')
        assert sql_tables(root/'restored.db',receipt['tables'])==receipt['tables']
        check_storage(root);assert crash_check(root,receipt['crashes'])==12
    assert all(receipt['controls'].values())
    controls={}
    def reject(name,change):
        bad=copy.deepcopy(receipt);change(bad)
        try:inspect(out/'archive.db',bad,f,raw,pri)
        except AssertionError:controls[name]=True
        else:controls[name]=False
    reject('source-binding',lambda r:r['archive']['journal'][0].__setitem__(2,'0'*64))
    reject('journal-outcome',lambda r:r['archive']['journal'][0].__setitem__(3,'published'))
    reject('duplicate-effect',lambda r:r['tables']['publications'].append(r['tables']['publications'][0]))
    reject('wrong-scope',lambda r:r['tables']['tickets'][0].__setitem__(3,999))
    assert all(controls.values())
    savings=1-result['logical']['raw_distinct']/result['logical']['raw_inline']
    summary=result|{'source_raw_savings':savings,'controls':controls|receipt['controls'],'crashes':12,'gates':{'retention_replay':True,'authority':True,'crash':True,'corruptions':True,'logical_savings':savings>=.2},'timing':json.loads((out/'timing.json').read_text()),'repeat_timing':json.loads((repeat/'timing.json').read_text()),'audit_s':time.perf_counter()-start,'audit_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('prep',type=Path);a.add_argument('scores',type=Path);a.add_argument('out',type=Path);a.add_argument('repeat',type=Path);z=a.parse_args();audit(z.prep,z.scores,z.out,z.repeat)
