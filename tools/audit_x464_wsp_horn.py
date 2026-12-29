import collections,copy,gzip,hashlib,json,random,sys,time
from pathlib import Path
import pyarrow.parquet as pq
def hash_bytes(x):return hashlib.sha256(x).hexdigest()
def lit(person,text):
    neg=text.lower().startswith('not ')
    return person,text.lower().removeprefix('not '),neg
def fact(text):
    a,b=text.split(' is ',1)
    assert a[0].isupper() and a.isalpha() and b.removeprefix('not ').islower() and b.removeprefix('not ').isalpha()
    return lit(a,b)
def parse(t,questions):
    f=set();r=[];generic=[]
    for s in t.rstrip('.').split('. '):
        if s.startswith('If '):
            body,head=s[3:].split(' then ')
            left=body.split(' and ')
            if left[0].startswith(('someone is ','something is ')):
                generic.append(tuple([left[0].split(' is ',1)[1],*left[1:]])+(head.split(' ',2)[2],))
            else:r.append((tuple(map(fact,left)),fact(head)))
        elif ' people are ' in s or ' things are ' in s:
            delim=' people are ' if ' people are ' in s else ' things are '
            body,head=s.removeprefix('All ').split(delim)
            generic.append(tuple(body.lower().split(', '))+(head,))
        else:f.add(fact(s))
    q=[fact(x.rstrip('.')) for x in questions];names=sorted({x[0] for x in list(f)+q+[x for b,h in r for x in (*b,h)]})
    for g in generic:
        for n in names:r.append((tuple(lit(n,x) for x in g[:-1]),lit(n,g[-1])))
    a=set(f)|set(q)|{x for b,h in r for x in (*b,h)};a|={(n,p,not z) for n,p,z in a}
    return sorted(a),f,r,q
def snapshot(atoms,facts,rules):
    f=set(facts);hist=[hash_bytes(bytes(x in f for x in atoms))];states=[set(f)]
    for _ in range(len(atoms)+1):
        nxt=set(f)
        for b,h in rules:
            if not set(b)-f:nxt.add(h)
        hist.append(hash_bytes(bytes(x in nxt for x in atoms)));states.append(nxt)
        if nxt==f:break
        f=nxt
    # Independently check the least fixed point with sequential scan order.
    alt=set(facts)
    while True:
        n=len(alt)
        for b,h in reversed(rules):
            if set(b)<=alt:alt.add(h)
        if len(alt)==n:break
    assert alt==states[-1]
    return hist,states
def verdict(state,q):
    a=q in state;b=(q[0],q[1],not q[2]) in state
    return {(True,True):'Conflict',(True,False):'True',(False,True):'False',(False,False):'Unknown'}[a,b]
def check(r,qs):
    t=qs[0]['theory'];assert r['source_hash']==hash_bytes(t.encode()) and r['gold']==[q['answer'] for q in qs] and r['depth']==[q['QDep'] for q in qs] and r['questions']==len(qs)
    if r['hold']:return
    atoms,f,rule,q=parse(t,[x['question'] for x in qs]);h,s=snapshot(atoms,f,rule);assert r['trace']==h and r['atoms']==len(atoms) and r['rules']==len(rule)
    for m,i in [('fact',0),('fixed1',1),('fixed2',2),('fixed4',4),('adaptive',len(s)-1)]:
        assert r['pred'][m]==[verdict(s[min(i,len(s)-1)],x) for x in q]
    for name,ff,rr in [('dropfact',f-{min(f)} if f else f,rule),('droprule',f,rule[1:])]:
        h,s=snapshot(atoms,ff,rr);p=[verdict(s[-1],x) for x in q];assert r['interventions'][name]==dict(digest=h,pred=p,changed=sum(x!=y for x,y in zip(p,r['pred']['adaptive'])))
def main(src,d):
    start=time.process_time();raw=gzip.decompress((d/'receipts.json.gz').read_bytes());rows=json.loads(raw);score=json.loads((d/'score.json').read_text());assert len(rows)==120
    dev=set(pq.read_table(src/'dev.parquet',columns=['id'])['id'].to_pylist());shelf=collections.defaultdict(list)
    for b in pq.ParquetFile(src/'test.parquet').iter_batches(columns=['id','theory','question','answer','QDep','config']):
        for x in b.to_pylist():
            if x['config']=='depth-5' and x['id'].startswith(('AttNeg-OWA','AttNoneg-OWA')) and x['id'] not in dev:shelf[x['id']].append(x)
    rng=random.Random(4642026);ids=[k for p in ('AttNeg-OWA','AttNoneg-OWA') for k in rng.sample(sorted(k for k in shelf if k.startswith(p)),60)];assert [r['id'] for r in rows]==ids
    counts=collections.Counter();deep=collections.Counter();mutations=0
    for r in rows:
        check(r,shelf[r['id']]);counts['questions']+=r['questions'];deep['questions']+=sum(x>=3 for x in r['depth'])
        if r['hold']:continue
        counts['supported']+=1;mutations+=len(r['interventions'])
        for m,p in r['pred'].items():
            counts[m]+=sum(x==y for x,y in zip(p,r['gold']));deep[m]+=sum(x==y and z>=3 for x,y,z in zip(p,r['gold'],r['depth']))
    assert dict(counts)==score['scores'] and dict(deep)==score['deep']
    rejected=0;r0=next(r for r in rows if not r['hold'])
    for kind in ('pred','digest'):
        r=copy.deepcopy(r0)
        if kind=='pred':r['pred']['adaptive'][0]='Bogus'
        else:r['trace'][0]='0'*64
        try:check(r,shelf[r['id']])
        except AssertionError:rejected+=1
        else:raise AssertionError('accepted corruption')
    assert rejected==2 and hash_bytes(raw)==score['receipt_sha256']
    (d/'audit.json').write_text(json.dumps(dict(counts=dict(counts),deep=dict(deep),mutations=mutations,corruptions_rejected=rejected,cpu_s=time.process_time()-start,receipt_sha256=hash_bytes(raw)),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
