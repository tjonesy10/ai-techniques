"""Paired independently annotated outcomes with budgeted second reviews."""
import collections,csv,gzip,hashlib,io,json,re,resource,sys,time,unicodedata,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'runs/X500-heldout-001'
PIN='e85cec5909f076c6f584322c7f05cae44dcacaec93758c110a26fcceaa8da0ce'
EX='f1fbde25beb48b8ba727a6159ca9ab80a8349e20a6c13a7869998bc5bf9cdcaa'
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def digest(x):return h(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False))
def norm(s):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',s).casefold()))
def aliases(a):return tuple(sorted({norm(x) for x in a if norm(x)}))
def load(zp,cp):
    assert hashlib.sha256(zp.read_bytes()).hexdigest()==PIN
    cb=cp.read_bytes();assert hashlib.sha256(cb).hexdigest()==EX
    old=list(csv.DictReader(io.StringIO(cb.decode('utf-8-sig'))));ids={str(r['id']) for r in old};qs={norm(r['vagueQuestion']) for r in old}
    with zipfile.ZipFile(zp) as z: data=json.loads(z.read('dev.json'))
    ic=collections.Counter(str(r['id']) for r in data);qc=collections.Counter(norm(r['question']) for r in data)
    rows=[];skip=collections.Counter()
    for r in data:
        ident=str(r['id']);q=norm(r['question'])
        if ident in ids or q in qs:skip['prior']+=1;continue
        if not q or ic[ident]!=1 or qc[q]!=1 or len(r['annotations'])<2:skip['nonunique_or_single']+=1;continue
        anns=[]
        for a in r['annotations']:
            if a['type']=='singleAnswer': pairs=[(q,aliases(a['answer']))]
            elif a['type']=='multipleQAs':pairs=[(norm(p['question']),aliases(p['answer'])) for p in a['qaPairs']]
            else: pairs=[]
            anns.append(pairs)
        nq=aliases(r['nq_answer'])
        if not nq or any(not a or any(not q0 or not v for q0,v in a) for a in anns):skip['invalid']+=1;continue
        rows.append((ident,anns,nq))
    return sorted(rows),dict(skip)
def cover(a,b):return bool(set(a)&set(b))
def unique(pairs,byq=False):
    seen=set();out=[]
    for q,a in pairs:
        key=q if byq else a
        if key not in seen:seen.add(key);out.append((q,a))
    return out
def counts(pairs,initial,other,nq,third):
    vals=[a for _,a in pairs]
    novelty=[b for b in sorted({a for _,a in other}) if not any(cover(b,a) for _,a in initial)]
    return dict(options=len(pairs)+1,novel=len(novelty),novel_retained=sum(b in vals for b in novelty),
                nq=int(any(cover(nq,a) for a in vals)),third=len(third),
                third_covered=sum(any(cover(b,a) for a in vals) for b in third))
def run(zp,cp):
    st=time.process_time();rows,skip=load(zp,cp);parse=time.process_time()-st
    views=[(ident,i,anns[i],anns[1-i],nq,sorted({a for _,a in anns[2]}) if len(anns)>2 else []) for ident,anns,nq in rows for i in (0,1)]
    rank=lambda v:h('X500|'+v[0]+'|'+str(v[1]));n=len(views)//2
    keys=lambda seq:{(v[0],v[1]) for v in seq[:n]}
    chosen={'hash50':keys(sorted(views,key=rank)),'singleton50':keys(sorted(views,key=lambda v:(len(unique(v[2]))!=1,rank(v)))),'multi50':keys(sorted(views,key=lambda v:(len(unique(v[2]))==1,rank(v))))}
    policies=('initial','always','hash50','singleton50','multi50','qmerge')
    metrics={p:collections.Counter() for p in policies};receipts=[];st=time.process_time()
    for ident,i,a,b,nq,third in views:
        for p in policies:
            review=p in ('always','qmerge') or (ident,i) in chosen.get(p,set())
            pairs=unique(a+b if review else a,byq=p=='qmerge')
            c=counts(pairs,a,b,nq,third);c['reviews']=int(review);c['views']=1
            metrics[p].update(c)
            r=dict(id=h(ident),index=i,policy=p,source=digest([ident,i,a,b,nq,third]),initial=digest(a),review=review,discovered=digest(b) if review else None,options=[digest(x) for x in pairs],counts=c)
            r['receipt']=digest(r);receipts.append(r)
    metrics={k:dict(v) for k,v in metrics.items()}
    M=metrics;H=M['hash50'];S=M['singleton50'];A=M['always'];I=M['initial']
    gates=[len(rows)>=300 and sum(len(a)>2 for _,a,_ in rows)>=30,None,
        A['novel_retained']==A['novel'] and A['nq']>=I['nq'] and A['third_covered']>=I['third_covered'],
        S['reviews']==H['reviews'] and S['novel_retained']-H['novel_retained']>=.05*S['novel'],
        S['nq']-I['nq']>=.03*len(views) and S['third_covered']>=I['third_covered'],
        S['options']<=.8*A['options'] and S['nq']>=.9*A['nq']]
    OUT.mkdir(exist_ok=True)
    with gzip.GzipFile(filename='',mode='wb',fileobj=(OUT/'receipts.jsonl.gz').open('wb'),mtime=0) as f:
        for r in receipts:f.write((json.dumps(r,sort_keys=True)+'\n').encode())
    result=dict(groups=len(rows),third_groups=sum(len(a)>2 for _,a,_ in rows),views=len(views),skip=skip,metrics=metrics,gates=gates,parse_cpu_s=parse,policy_cpu_s=time.process_time()-st,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (OUT/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
