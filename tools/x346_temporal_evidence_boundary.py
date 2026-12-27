"""Question-bound temporal comparison using exact text witness receipts."""
import argparse,collections,hashlib,json,re,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SALT="x346-temporal-evidence-v1:"
SHA="c0d8b60b9026b728fb07ad74c5252a0f188f6942e8ba5c02df4dfa369502ea8d"
Q=re.compile(r"^Which film (came out|was released) (first|earlier|more recently),\s*(.*?)\?$",re.I)
YEAR=re.compile(r"\b(?:18|19|20)\d{2}\b")
YEAR_DESCRIPTOR=re.compile(r"\b(?:is|was)\s+(?:a|an|the)\s+(?:[\w-]+\s+){0,2}(?P<year>(?:18|19|20)\d{2})\s+(?:[\w-]+\s+){0,8}film\b",re.I)
YEAR_RELEASE=re.compile(r"\b(?:was|is)\s+(?:released|premiered)\s+(?:in|on)\s+(?:[A-Za-z]+\s+\d{1,2},?\s+|\d{1,2}\s+[A-Za-z]+\s+)?(?P<year>(?:18|19|20)\d{2})\b",re.I)
def dig(s):return hashlib.sha256(s.encode()).hexdigest()
def norm(s):return " ".join(re.findall(r"\w+",s.casefold(),re.UNICODE))
def title_base(t):return norm(re.sub(r"\s*\([^()]*\)$","",t))
def parse(q,docs):
    m=Q.fullmatch(q); 
    if not m:return None
    text=m[3];pairs=[]
    for i in re.finditer(r" or ",text,re.I):
        a,b=text[:i.start()],text[i.end():]
        aa=[d for d in docs if norm(d)==norm(a)];bb=[d for d in docs if norm(d)==norm(b)]
        if len(aa)==len(bb)==1 and aa[0]!=bb[0]:pairs.append((aa[0],bb[0],a,b,m[2].lower()=="more recently"))
    return pairs[0] if len(pairs)==1 else None
def make_case(row):
    if row['type']!='comparison':return None
    docs=dict(json.loads(row['context']));p=parse(row['question'],docs)
    if p is None:return None
    a,b,qa,qb,newest=p
    ev=json.loads(row['evidences']);sup=json.loads(row['supporting_facts'])
    if len(ev)!=2 or len(sup)!=2 or any(e[1]!='publication date' or not YEAR.fullmatch(e[2]) for e in ev):return None
    # Labels construct and score fixtures, never enter the runtime.
    dates={norm(e[0]):int(e[2]) for e in ev};smap=dict(sup)
    if len(dates)!=2 or set(smap)!={a,b}:return None
    resolved=[]
    for d in (a,b):
        ys=[v for k,v in dates.items() if k in (norm(d),title_base(d))]
        if len(ys)!=1:return None
        y=ys[0];j=smap[d]
        if not 0<=j<len(docs[d]) or str(y) not in YEAR.findall(docs[d][j]):return None
        others=[i for i,s in enumerate(docs[d]) if i!=j and str(y) not in YEAR.findall(s) and YEAR.search(s)]
        if not others:return None
        neg=min(others,key=lambda i:dig(SALT+row['_id']+d+str(i)))
        extra=[i for i,s in enumerate(docs[d]) if i not in (j,neg)]
        if not extra:return None
        e=min(extra,key=lambda i:dig(SALT+"extra"+row['_id']+d+str(i)))
        resolved.append((y,j,neg,e))
    if resolved[0][0]==resolved[1][0]:return None
    winner=qa if (resolved[0][0]>resolved[1][0])==newest else qb
    if norm(winner)!=norm(row['answer']):return None
    return dict(id=row['_id'],q=row['question'],docs={t:docs[t] for t in (a,b)},targets=[a,b],labels=resolved,gold=winner)
def fixture(path):
    import pyarrow.parquet as pq
    with path.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==SHA
    cases=[];total=0
    for batch in pq.ParquetFile(path).iter_batches(batch_size=256):
        for row in batch.to_pylist():
            total+=1;c=make_case(row)
            if c:cases.append(c)
    assert total==12576
    # Exclude exact duplicate normalized questions and ensure disjoint target titles across selected cases.
    eligible=len(cases);out=[];seen=set();qs=set()
    for c in sorted(cases,key=lambda c:dig(SALT+c['id'])):
        ts={norm(t) for t in c['targets']};q=norm(c['q'])
        if ts&seen or q in qs:continue
        seen|=ts;qs.add(q);out.append(c)
        if len(out)==128:break
    return out,eligible
LEVELS=('missing','partial','sufficient','redundant')
def contexts(c,level):
    targets=c['targets'];which=int(dig(SALT+c['id']),16)%2
    out={}
    for k,t in enumerate(targets):
        _,gold,near,extra=c['labels'][k]
        inds=([near] if level=='missing' or (level=='partial' and k!=which) else [gold,near])
        if level=='redundant':inds.append(extra)
        out[t]=[(i,c['docs'][t][i]) for i in sorted(inds)]
    return out
def proposal(q,ctx,arm):
    parsed=parse(q,ctx)
    if not parsed:return None,[]
    a,b,qa,qb,newest=parsed;witness=[]
    for t in (a,b):
        found=[]
        for i,s in ctx[t]:
            if arm=='first_year':
                m=YEAR.search(s)
                if m:found.append((int(m.group()),i,m.start(),m.end(),dig(s)))
            else:
                for pat in (YEAR_DESCRIPTOR,YEAR_RELEASE):
                    for m in pat.finditer(s):
                        # Require title itself as subject before the relation, not a merely nearby year.
                        prefix=norm(s[:m.start()]);tb=title_base(t)
                        if prefix not in (norm(t),tb):continue
                        v=m.group('year');found.append((int(v),i,m.start('year'),m.end('year'),dig(s)))
        values={r[0] for r in found}
        if not found or (arm=='typed' and len(values)!=1):continue
        y,i,start,end,h=found[0];witness.append(dict(title=t,year=y,index=i,start=start,end=end,sha=h))
    if len(witness)!=2 or witness[0]['year']==witness[1]['year']:return None,witness
    y=qa if (witness[0]['year']>witness[1]['year'])==newest else qb
    return y,witness
def manifest(cs):
    return [dict(qid=c['id'],question_sha=dig(c['q']),gold_sha=dig(norm(c['gold'])),labels=[list(v) for v in c['labels']],title_sha=[dig(t) for t in c['targets']],contexts={l:dict((dig(t),[[i,dig(s)] for i,s in rows]) for t,rows in contexts(c,l).items()) for l in LEVELS}) for c in cs]
def trial(cs):
    rows=[];stats={}
    for c in cs:
        for level in LEVELS:
            ctx=contexts(c,level)
            for arm in ('first_year','typed'):
                tick=time.process_time();p,w=proposal(c['q'],ctx,arm);cpu=time.process_time()-tick
                is_sufficient=level in ('sufficient','redundant')
                valid=p is not None and norm(p)==norm(c['gold']) and [r['year'] for r in w]==[v[0] for v in c['labels']]
                rows.append(dict(qid=c['id'],level=level,arm=arm,release=p is not None,answer_sha=dig(norm(p)) if p else None,correct=bool(valid and is_sufficient),false_release=p is not None and not(valid and is_sufficient),witness=[{**x,'title':dig(x['title'])} for x in w],cpu_s=cpu))
    for arm in ('first_year','typed'):
        per={}
        for l in LEVELS:
            rr=[r for r in rows if r['arm']==arm and r['level']==l];per[l]=dict(correct=sum(r['correct'] for r in rr),released=sum(r['release'] for r in rr),false=sum(r['false_release'] for r in rr),cpu_s=sum(r['cpu_s'] for r in rr))
        by={(r['qid'],r['level']):r for r in rows if r['arm']==arm}
        per['chain_exact']=sum(not by[c['id'],'missing']['release'] and not by[c['id'],'partial']['release'] and by[c['id'],'sufficient']['correct'] and by[c['id'],'redundant']['correct'] for c in cs);stats[arm]=per
    t=stats['typed'];b=stats['first_year']
    gates=dict(no_early=t['missing']['released']+t['partial']['released']==0,complete=t['sufficient']['correct']>=.7*len(cs),redundant=t['redundant']['correct']>=t['sufficient']['correct']-2,no_false_complete=t['sufficient']['false']+t['redundant']['false']==0,chain_gain=t['chain_exact']>=b['chain_exact']+.2*len(cs),cost=sum(t[l]['cpu_s'] for l in LEVELS)<=4*sum(b[l]['cpu_s'] for l in LEVELS))
    return rows,dict(n=len(cs),arms=stats,gates=gates)
def audit(cs,rows,r):
    fresh,report=trial(cs)
    assert len(rows)==len(fresh)==len(cs)*8
    assert [{k:v for k,v in x.items() if k!='cpu_s'} for x in rows]==[{k:v for k,v in x.items() if k!='cpu_s'} for x in fresh]
    for a,x in report['arms'].items():
        assert x['chain_exact']==r['arms'][a]['chain_exact']
        for l in LEVELS:assert all(x[l][k]==r['arms'][a][l][k] for k in ('correct','released','false'))
    # Independently verify exact offsets and source identity for each receipt.
    by={c['id']:c for c in cs};count=0
    for row in rows:
        c=by[row['qid']];ctx=contexts(c,row['level']);lookup={(dig(t),i):s for t,ss in ctx.items() for i,s in ss}
        for w in row['witness']:
            s=lookup[w['title'],w['index']];assert dig(s)==w['sha'] and s[w['start']:w['end']]==str(w['year']);count+=1
    return dict(verified_rows=len(rows),verified_witnesses=count,verified_source_cases=len(cs))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--prepare-only',action='store_true');p.add_argument('--audit',action='store_true');a=p.parse_args();cs,n=fixture(a.source);a.output.mkdir(parents=True,exist_ok=True);m=manifest(cs);print('eligible',n,'selected',len(cs))
    if a.prepare_only:(a.output/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    else:
        assert m==json.loads((ROOT/'runs/X346-heldout-001/manifest.json').read_text())
        if a.audit:
            rows=[json.loads(x) for x in (a.output/'rows.jsonl').read_text().splitlines()];r=json.loads((a.output/'report.json').read_text());v=audit(cs,rows,r);(a.output/'audit.json').write_text(json.dumps(v,indent=2)+'\n');print(v)
        else:
            rows,r=trial(cs);r['eligible']=n;(a.output/'rows.jsonl').write_text(''.join(json.dumps(x,sort_keys=True)+'\n' for x in rows));(a.output/'report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
