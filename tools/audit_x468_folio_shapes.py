"""Independent split-on-top-level parser and indexed join receipt verification."""
import collections,gzip,hashlib,itertools,json,random,re,sys,time
from pathlib import Path
from runtime.wsp_factored import Atom,Rule,indexed_trace
from tools.x468_folio_shapes import HASHES,HOLD

NAME=r'[A-Za-z0-9_\-+]+'
def unwrap(s):
    while s.startswith('(') and s.endswith(')'):
        depth=0
        for i,c in enumerate(s):
            depth+=(c=='(')-(c==')')
            if depth<0:raise ValueError
            if not depth:break
        if i!=len(s)-1:break
        s=s[1:-1]
    return s
def split(s,op):
    depth=0;pieces=[];start=0
    for i,c in enumerate(s):
        depth+=(c=='(')-(c==')')
        if depth<0:raise ValueError
        if c==op and depth==0:pieces.append(s[start:i]);start=i+1
    if depth:raise ValueError
    return pieces+[s[start:]]
def lit(s):
    s=unwrap(s);neg=s.startswith('¬')
    if neg:s=unwrap(s[1:])
    m=re.fullmatch(r'('+NAME+r')\(('+NAME+r')(?:,('+NAME+r'))?\)',s)
    if not m:raise ValueError
    return (m[1],int(neg),tuple(v for v in m.groups()[1:] if v is not None))
def independent(f):
    # Read quantifiers from original whitespace before dropping it; supports compact ∀x(...).
    f=f.strip();vs=[]
    while f.startswith('∀'):
        m=re.match(r'∀\s*([a-zA-Z]\w*)',f)
        if not m or m[1] in vs:return HOLD
        vs.append(m[1]);f=f[m.end():].strip()
    if len(vs)>4:return HOLD
    try:
        if re.search(r'[A-Za-z0-9_+\-]\s+[A-Za-z0-9_+\-]',f):return HOLD
        s=unwrap(re.sub(r'\s+','',f));parts=split(s,'→')
        if not vs and len(parts)==1:
            kind='fact';aa=[lit(parts[0])]
        elif vs and len(parts)==2:
            def flat(t):
                t=unwrap(t);parts=split(t,'∧')
                return [lit(t)] if len(parts)==1 else sum((flat(p) for p in parts),[])
            body=flat(parts[0]);head=lit(parts[1]);aa=body+[head];kind='rule'
            bd={t for _,_,ts in body for t in ts if t in vs}
            if not bd or len(body)>4 or not {t for t in head[2] if t in vs}<=bd:return HOLD
        else:return HOLD
        if any(t in ('x','y','z','w','u','v') and t not in vs for _,_,ts in aa for t in ts):return HOLD
        # Independently derive equality-class IDs from first occurrence.
        preds=list(dict.fromkeys(p for p,_,_ in aa));vars=list(dict.fromkeys(t for _,_,ts in aa for t in ts if t in vs));consts=list(dict.fromkeys(t for _,_,ts in aa for t in ts if t not in vs))
        if any(len({len(ts) for p,_,ts in aa if p==k})!=1 for k in preds):return HOLD
        return json.dumps([kind,[[preds.index(p),neg,['v'+str(vars.index(t)) if t in vs else 'c'+str(consts.index(t)) for t in ts]] for p,neg,ts in aa]],separators=(',',':'))
    except (ValueError,IndexError,RecursionError):return HOLD

def source(root,split):
    raw=(root/f'folio-{split}.jsonl').read_bytes();assert hashlib.sha256(raw).hexdigest()==HASHES[split]
    groups=collections.defaultdict(set)
    for row in map(json.loads,raw.splitlines()):
        key=row.get('story_id','premises-'+hashlib.sha256(json.dumps(row['premises'],ensure_ascii=False).encode()).hexdigest())
        groups[key].add(json.dumps([row['premises'],row['premises-FOL']],ensure_ascii=False))
    out=[];bad=[]
    for k,v in sorted(groups.items()):
        assert len(v)==1
        text,forms=json.loads(next(iter(v)))
        if len(text)!=len(forms):bad.append(k);continue
        out.extend((k,i,t,f,independent(f)) for i,(t,f) in enumerate(zip(text,forms)))
    return out,bad

def reference(label,seed):
    if label==HOLD:return None
    kind,items=json.loads(label);n=max(4,1+max((int(t[1:]) for _,_,ts in items for t in ts if t.startswith('c')),default=-1))
    aa=[Atom(f'p{p}n{neg}',tuple(int(t[1:]) if t[0]=='c' else t for t in ts)) for p,neg,ts in items]
    schema={a.predicate:len(a.terms) for a in aa};rng=random.Random(seed)
    facts={(p,ts) for p,ar in schema.items() for ts in itertools.product(range(n),repeat=ar) if rng.random()<.25}
    rules=[]
    if kind=='fact':facts.add((aa[0].predicate,aa[0].terms))
    else:rules=[Rule(tuple(aa[:-1]),aa[-1])]
    return hashlib.sha256(b''.join(indexed_trace(n,schema,rules,facts))).hexdigest()

def audit(rows,src,train,score):
    assert len(rows)==len(src);tx={re.sub(r'\s+',' ',r[2].strip().lower()) for r in train};classes={r[4] for r in train};counts=collections.Counter();metrics=collections.defaultdict(collections.Counter)
    for j,(row,(story,i,t,f,truth)) in enumerate(zip(rows,src)):
        assert (row['story'],row['index'],row['source_sha'])==(story,i,hashlib.sha256(t.encode()).hexdigest())
        assert row['gold']==truth,(story,i,f,row['gold'],truth)
        assert row['overlap']==(re.sub(r'\s+',' ',t.strip().lower()) in tx)
        assert reference(truth,4680000+j)==row['gold_trace']
        counts['gold_traces']+=truth!=HOLD
        supported=truth!=HOLD
        for name,v in row['choices'].items():
            cand=v['candidate'];assert all(x in classes for x in v['top'])
            assert cand==(HOLD if row['overlap'] else v['top'][0])
            assert v['trace']==reference(cand,4680000+j)
            g=cand if v['confidence'] is not None and v['confidence']>=.90 else HOLD
            counts['candidate_traces']+=cand!=HOLD
            metrics[name].update(total=1,exact=int(cand==truth),supported_exact=int(supported and cand==truth),unsupported_held=int(not supported and cand==HOLD),wrong_proposal=int(cand!=HOLD and cand!=truth),top5_supported=int(not row['overlap'] and supported and truth in v['top']),gated_exact=int(supported and g==truth),gated_wrong=int(g!=HOLD and g!=truth),held=int(cand==HOLD))
    assert metrics==score['metrics']
    return counts
if __name__=='__main__':
    st=time.process_time();src=Path(sys.argv[1]);out=Path(sys.argv[2]);train,badtrain=source(src,'train');test,badtest=source(src,'validation');raw=gzip.decompress((out/'receipts.json.gz').read_bytes());rows=json.loads(raw);score=json.loads((out/'score.json').read_text())
    counts=audit(rows,test,train,score);rejected=0
    for k,val in [('gold','bad'),('gold_trace','0'*64)]:
        bad=json.loads(raw);bad[0][k]=val
        try:audit(bad,test,train,score)
        except AssertionError:rejected+=1
    assert rejected==2
    (out/'audit.json').write_text(json.dumps(dict(counts=counts,excluded_train_story_ids=badtrain,excluded_validation_story_ids=badtest,corruptions_rejected=rejected,cpu_s=time.process_time()-st,sha256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True)+'\n')
