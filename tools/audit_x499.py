"""Recount from source group/candidate identities and published hashed receipts."""
import collections,csv,gzip,hashlib,json,re,sys,unicodedata
from pathlib import Path
p=Path(sys.argv[1]);source=Path(sys.argv[2])
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def canon(x):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',x).casefold()))
def bucket(x):return sha('|'.join(sorted(set(filter(None,map(canon,x.split(';')))))))
assert hashlib.sha256(source.read_bytes()).hexdigest()=='f1fbde25beb48b8ba727a6159ca9ab80a8349e20a6c13a7869998bc5bf9cdcaa'
groups=collections.defaultdict(list)
with source.open(encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):groups[canon(r['vagueQuestion'])].append(r)
eligible={}
for k,v in groups.items():
    if not k or len(v)<2 or len({canon(r['clearQuestion']) for r in v})!=len(v):continue
    if len({r['id'] for r in v})!=1 or len({canon(r['clarifyingQuestion']) for r in v})!=1:continue
    if any(not canon(r[x]) for r in v for x in ('clearQuestion','clarifyingQuestion','clarification')) or any(not any(map(canon,r['answers'].split(';'))) for r in v):continue
    eligible[k]=sorted(v,key=lambda r:sha(canon(r['clearQuestion'])))
ranking=sorted(eligible,key=lambda k:sha('X499|'+k));n=len(ranking)
splits=(ranking[:n//2],ranking[n//2:3*n//4],ranking[3*n//4:])
expected={sha(k):[bucket(r['answers']) for r in eligible[k]] for k in splits[2]}
s=json.loads((p/'summary.json').read_text());assert s['split_digests']==[sha('|'.join(map(sha,g))) for g in splits]
t=collections.defaultdict(collections.Counter);gc=collections.defaultdict(lambda:collections.defaultdict(list));seen=set()
def valid(r):
    a=expected[r['group']];idx=r['indices'];i=r['target']
    return (r['candidate_count']==len(a) and r['buckets']==a and type(i)==int and 0<=i<len(a) and bool(idx) and len(idx)==len(set(idx)) and all(type(j)==int and 0<=j<len(a) for j in idx) and r['outcomes']==sorted({a[j] for j in idx}) and r['intent_covered']==(i in idx) and r['outcome_covered']==(a[i] in r['outcomes']))
mut=0
for r in map(json.loads,gzip.open(p/'receipts.jsonl.gz','rt')):
    arm,g,i=r['arm'],r['group'],r['target'];key=(arm,g,i)
    assert key not in seen and valid(r);seen.add(key);ic,oc=r['intent_covered'],r['outcome_covered'];b=r['outcomes'];idx=r['indices']
    x=t[arm];x['rows']+=1;x['intent_covered']+=ic;x['outcome_covered']+=oc;x['candidate_options']+=len(idx)+1;x['outcome_options']+=len(b)+1;x['singleton_outcomes']+=len(b)==1;x['singleton_correct']+=len(b)==1 and oc;x['singleton_wrong']+=len(b)==1 and not oc
    gc[arm][g].append((ic,oc))
    if arm=='outcome95':
        assert not valid(r|{'buckets':['0'*64]*r['candidate_count']})
        assert not valid(r|{'target':r['candidate_count']})
        mut+=2
for arm,x in t.items():
    x['groups']=len(gc[arm]);x['all_intent_groups']=sum(all(i for i,o in v) for v in gc[arm].values());x['all_outcome_groups']=sum(all(o for i,o in v) for v in gc[arm].values())
assert dict(t)==s['metrics'];assert len(seen)==8*sum(len(v) for v in expected.values())
print(json.dumps({'receipts':len(seen),'groups':len(expected),'source_bound_mutations_rejected':mut,'recount':t},indent=2))
