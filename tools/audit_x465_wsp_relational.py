import collections,copy,gzip,hashlib,json,random,sys,time
from pathlib import Path
import pyarrow.parquet as pq
def hash_bytes(x):return hashlib.sha256(x).hexdigest()
# Independent token parser; uses source vocabulary and explicit variable substitution.
NAMES={'bald eagle','bear','cat','cow','dog','lion','mouse','rabbit','squirrel','tiger'}
PROPS={'big','blue','cold','green','kind','nice','red','rough','round','young'}
VERBS={'chase','eat','like','need','see','visit'}
def subject(tokens):
    if tokens[0]=='the':
        n=3 if tokens[1]=='bald' else 2
        assert ' '.join(tokens[1:n]) in NAMES
        return ' '.join(tokens[:n]),tokens[n:]
    assert tokens[0] in ('someone','something','they','it')
    return '$x',tokens[1:]
def fact(text):
    who,rest=subject(text.lower().split())
    if rest[0] in ('is','are'):
        p=rest[-1];assert p in PROPS and rest[1:-1] in ([],['not'])
        return who,('property',p),'not' in rest
    neg=rest[:2] in (['does','not'],['do','not'])
    if neg:rest=rest[2:]
    v=rest[0].removesuffix('s');assert v in VERBS
    other,remain=subject(rest[1:]);assert other!='$x' and remain==[]
    return who,(v,other),neg
def parse(t,questions):
    f=set();templates=[];q=[fact(x.rstrip('.')) for x in questions]
    for s in t.rstrip('.').split('. '):
        if s.startswith('If '):
            lhs,rhs=s[3:].split(' then ');body=[]
            for x in lhs.split(' and '):
                p=x.removeprefix('not ')
                if p in PROPS:
                    assert body and body[-1][1][0]=='property'
                    body.append((body[-1][0],('property',p),x.startswith('not ')))
                else:body.append(fact(x))
            templates.append((tuple(body),fact(rhs)))
        elif ' people are ' in s or ' things are ' in s:
            sep=' people are ' if ' people are ' in s else ' things are '
            a,b=s.removeprefix('All ').split(sep)
            templates.append((tuple(fact('someone is '+x) for x in a.split(', ')),fact('someone is '+b)))
        else:f.add(fact(s))
    names=set()
    for a in list(f)+q+[x for b,h in templates for x in (*b,h)]:
        assert isinstance(a[1],tuple)
        if a[0]!='$x':names.add(a[0])
        if a[1][0]!='property':names.add(a[1][1])
    r=[]
    for body,head in templates:
        for name in sorted(names) if any(a[0]=='$x' for a in (*body,head)) else [None]:
            def inst(a):return (name,a[1],a[2]) if a[0]=='$x' else a
            r.append((tuple(inst(x) for x in body),inst(head)))
    a=f|set(q)|{x for b,h in r for x in (*b,h)};a|={(n,p,not z) for n,p,z in a}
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
    if r['hold']:
        try:parse(t,[x['question'] for x in qs])
        except (ValueError,AssertionError,IndexError):return
        raise AssertionError('unsupported theory parsed independently')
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
            if x['config']=='depth-5' and x['id'].startswith(('RelNeg-OWA','RelNoneg-OWA')) and x['id'] not in dev:shelf[x['id']].append(x)
    rng=random.Random(4652026);ids=[k for p in ('RelNeg-OWA','RelNoneg-OWA') for k in rng.sample(sorted(k for k in shelf if k.startswith(p)),60)];assert [r['id'] for r in rows]==ids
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
