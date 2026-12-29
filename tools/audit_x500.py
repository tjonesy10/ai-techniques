"""Reconstruct source, policy decisions, outcomes and receipt controls without importing evaluator."""
import collections,csv,gzip,hashlib,io,json,re,sys,unicodedata,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];O=ROOT/'runs/X500-heldout-001'
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def D(x):return H(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')))
def N(x):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',x).casefold()))
def A(x):return sorted(set(filter(None,map(N,x))))
z,c=Path(sys.argv[1]),Path(sys.argv[2])
assert hashlib.sha256(z.read_bytes()).hexdigest()=='e85cec5909f076c6f584322c7f05cae44dcacaec93758c110a26fcceaa8da0ce'
assert hashlib.sha256(c.read_bytes()).hexdigest()=='f1fbde25beb48b8ba727a6159ca9ab80a8349e20a6c13a7869998bc5bf9cdcaa'
old=list(csv.DictReader(io.StringIO(c.read_text(encoding='utf-8-sig'))));oi={r['id'] for r in old};oq={N(r['vagueQuestion']) for r in old}
with zipfile.ZipFile(z) as f:d=json.loads(f.read('dev.json'))
ids=collections.Counter(str(r['id']) for r in d);qs=collections.Counter(N(r['question']) for r in d)
v={}
for r in d:
    k=str(r['id']);q=N(r['question'])
    if k in oi or q in oq or not q or ids[k]!=1 or qs[q]!=1 or len(r['annotations'])<2:continue
    sets=[]
    for an in r['annotations']:
        p=[[q,A(an['answer'])]] if an['type']=='singleAnswer' else [[N(x['question']),A(x['answer'])] for x in an['qaPairs']] if an['type']=='multipleQAs' else []
        sets.append(p)
    nq=A(r['nq_answer'])
    if not nq or any(not p or any(not x[0] or not x[1] for x in p) for p in sets):continue
    third=[list(t) for t in sorted({tuple(x[1]) for x in sets[2]})] if len(sets)>2 else []
    for i in range(2):v[(H(k),i)]=(k,sets[i],sets[1-i],nq,third)
rank=lambda key:H('X500|'+v[key][0]+'|'+str(key[1]))
single=lambda key:len({tuple(x[1]) for x in v[key][1]})==1
half=len(v)//2
pol={'hash50':set(sorted(v,key=rank)[:half]),'singleton50':set(sorted(v,key=lambda k:(not single(k),rank(k)))[:half]),'multi50':set(sorted(v,key=lambda k:(single(k),rank(k)))[:half])}
policies={'initial','always','qmerge',*pol}
def expected(r):
    p=r['policy'];key=(r['id'],r['index']);k,a,b,nq,third=v[key]
    review=p in ('always','qmerge') or key in pol.get(p,set())
    seen=set();pairs=[]
    for x in a+(b if review else []):
        sig=x[0] if p=='qmerge' else tuple(x[1])
        if sig not in seen:pairs.append(x);seen.add(sig)
    answers={tuple(x[1]) for x in pairs}
    first=[set(x[1]) for x in a]
    novel={tuple(x[1]) for x in b if all(set(x[1]).isdisjoint(y) for y in first)}
    counts=dict(options=len(pairs)+1,novel=len(novel),novel_retained=len(novel&answers),nq=int(any(set(nq).intersection(y) for y in answers)),third=len(third),third_covered=sum(any(set(x).intersection(y) for y in answers) for x in third),reviews=int(review),views=1)
    return dict(id=key[0],index=key[1],policy=p,source=D([k,key[1],a,b,nq,third]),initial=D(a),review=review,discovered=D(b) if review else None,options=list(map(D,pairs)),counts=counts)
def valid(r):
    x=r.copy();receipt=x.pop('receipt',None)
    return x==expected(r) and receipt==D(x)
tallies={p:collections.Counter() for p in policies};seen=set();mutations=0
with gzip.open(O/'receipts.jsonl.gz','rt') as f:
    for line in f:
        r=json.loads(line);key=(r['id'],r['index'],r['policy']);assert key not in seen and valid(r);seen.add(key);tallies[r['policy']].update(r['counts'])
        for field,val in [('source','0'*64),('options',[]),('review',not r['review'])]:
            x=r.copy();x[field]=val;x.pop('receipt');x['receipt']=D(x);assert not valid(x);mutations+=1
assert len(seen)==len(v)*len(policies)
s=json.loads((O/'summary.json').read_text());assert s['metrics']=={p:dict(c) for p,c in tallies.items()}
s['gates'][1]=True
(O/'summary.json').write_text(json.dumps(s,indent=2)+'\n')
(O/'audit.json').write_text(json.dumps({'receipts':len(seen),'mutations':mutations,'recount':s['metrics']},indent=2)+'\n')
print(len(seen),mutations,s['gates'])
