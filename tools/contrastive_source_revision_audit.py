"""Independent source grouping, feature and frozen-weight audit for X125."""
import argparse,hashlib,json,math,re,time,resource
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
PINS=[('dev','544934677f5d133873e6d38f4557f8966f4efa5d3d70874ffe6913f2091b86b5'),('test','7ad1808dbc30c62e0a1427a53022d0dfaff668a1fde3c4b612a2d266edd753ad')]
TS=[.5,.55,.6,.65,.7,.75,.8,.85,.9,.95,.99]
def digest(x):return hashlib.sha256(x.encode('utf-8')).hexdigest()
def groupkey(r):return (r['page'],r['case_id'],r['claim'])
def key(pair):return digest(json.dumps(list(groupkey(pair[0])),ensure_ascii=False,separators=(',',':')))
def order(r):return digest(r['unique_id']+r['evidence'])
def load(path):
    banks={};lineage={}
    for split,h in PINS:
        raw=(path/(split+'.jsonl')).read_bytes();assert hashlib.sha256(raw).hexdigest()==h
        count=Counter();best={}
        for line in raw.splitlines():
            r=json.loads(line);count['rows']+=1
            if r['revision_type']!='real' or not r['wiki_revision_id']:count['not_real_or_id']+=1;continue
            label=r['label']
            if label not in ('SUPPORTS','REFUTES'):count['nonbinary']+=1;continue
            g=best.setdefault(groupkey(r),{})
            if label not in g or order(r)<order(g[label]):g[label]=r
        count['groups']=len(best);candidates=[]
        for g in best.values():
            if len(g)!=2:count['one_label']+=1;continue
            p=sorted(g.values(),key=order)
            if p[0]['evidence']==p[1]['evidence']:count['same_text']+=1;continue
            candidates.append(p)
        seen=set();rows=[]
        for p in sorted(candidates,key=key):
            ks={(r['claim'],r['evidence']) for r in p}
            if ks.intersection(seen):count['duplicate_group']+=1;continue
            rows.append(p);seen.update(ks)
        count['eligible']=len(rows);banks[split]=rows;lineage[split]=dict(count)
    dev=banks['dev'];test=banks['test'];p={r[0]['page'] for r in dev};c={r[0]['case_id'] for r in dev};q={r[0]['claim'] for r in dev}
    e={r['evidence'] for pair in dev for r in pair};u={r['unique_id'] for pair in dev for r in pair}
    train=[a for a in dev if int(digest(a[0]['page']),16)%5];cal=[a for a in dev if not int(digest(a[0]['page']),16)%5]
    ov=Counter();test_clean=[]
    for a in test:
        f={'page':a[0]['page'] in p,'case':a[0]['case_id'] in c,'claim':a[0]['claim'] in q,'evidence':bool({r['evidence'] for r in a}&e),'unique_id':bool({r['unique_id'] for r in a}&u)}
        for k,v in f.items():ov[k]+=v
        if not any(f.values()):test_clean.append(a)
    lineage['overlaps']=dict(ov);lineage['available']={'train':len(train),'cal':len(cal),'test':len(test_clean)}
    groups={'train':train[:2000],'cal':cal[:500],'test':test_clean[:1000]}
    pages=[{a[0]['page'] for a in v} for v in groups.values()]
    assert all(not pages[i]&pages[j] for i in range(3) for j in range(i))
    return groups,lineage
def tokenize(s):return [m.group(0) for m in re.finditer(r"\b(?:\d+(?:[.,]\d+)*|[^\W\d_]+)\b",s.lower())]
def fraction(a,b):return a/b if b else a
def numeric(a):return set(t for t in a if t[0].isdigit())
def individual(c,e):
    x=tokenize(c);y=tokenize(e);s=set(x);t=set(y);both=s.intersection(t)
    xn=numeric(x);yn=numeric(y);neg=set('not no never none neither without'.split())
    z1={(x[i],x[i+1]) for i in range(len(x)-1)};z2={(y[i],y[i+1]) for i in range(len(y)-1)}
    cm=sum(min(x.count(w),y.count(w)) for w in both)
    return [len(x),len(y),fraction(len(both),len(s)),fraction(len(both),len(s|t)),cm,len(z1&z2),fraction(len(z1&z2),len(z1)),fraction(len(c),len(e)),len(xn&yn),fraction(len(xn&yn),len(xn)),len(xn^yn),sum(w in neg for w in y),len(both&neg),SequenceMatcher(a=x[:256],b=y[:256],autojunk=False).ratio(),float(e.lower().find(c.lower())>=0)]
def pair_features(c,a,b,af,bf):
    ct=set(tokenize(c));at=set(tokenize(a));bt=set(tokenize(b));onlya=at.difference(bt);onlyb=bt.difference(at)
    ai=len(ct&onlya);bi=len(ct&onlyb)
    return [x-y for x,y in zip(af,bf)]+[ai-bi,fraction(ai,len(onlya))-fraction(bi,len(onlyb)),len(onlya)-len(onlyb),len(numeric(ct)&onlya)-len(numeric(ct)&onlyb)]
def close(a,b):return math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-9)
def check_row(row,p,m,features=False):
    y=int(p[0]['label']=='SUPPORTS')
    assert row['id']==key(p) and row['label']==y
    assert row['row_ids']==[digest(a['unique_id']) for a in p] and row['source']==[digest(a['evidence']) for a in p]
    a,b,d=row['a'],row['b'],row['diff']
    if features:
        c=p[0]['claim'];x=p[0]['evidence'];z=p[1]['evidence'];af=individual(c,x);bf=individual(c,z);df=pair_features(c,x,z,af,bf)
        assert len(a)==len(af) and len(b)==len(bf) and len(d)==len(df)
        assert all(close(i,j) for ar,br in ((a,af),(b,bf),(d,df)) for i,j in zip(ar,br))
    vals=[sum((x-mean)/scale*w for x,mean,scale,w in zip(v,m['mean'],m['scale'],m['individual']))+m['intercept'] for v in (a,b)]
    logits={'individual':vals[0]-vals[1],'pair':sum(x/s*w for x,s,w in zip(d,m['rms'],m['pair'])),'lexical':a[3]-b[3]}
    assert all(close(x,y) for x,y in zip(vals,row['individual']))
    for k,l in logits.items():assert close(row['logits'][k],l) and close(row['reverse'][k],-l)
def confidence(x):return 1/(1+math.exp(-min(700,abs(x))))
def metric(rows,k,t=None):
    if t is None:return {'n':len(rows),'correct':sum(r['logits'][k]!=0 and (r['logits'][k]>0)==bool(r['label']) and (r['reverse'][k]>0)!=bool(r['label']) for r in rows),'ties':sum(r['logits'][k]==0 for r in rows)}
    chosen=[r for r in rows if r['logits'][k]!=0 and confidence(r['logits'][k])>=t]
    return {'accepted':len(chosen),'correct':sum((r['logits'][k]>0)==bool(r['label']) for r in chosen)}
def gate(cal,k):
    options=[]
    for t in TS:
        m=metric(cal,k,t)
        if m['correct']>=50 and m['correct']/m['accepted']>=.9:options.append((m['accepted'],-t))
    return -max(options)[1] if options else None
def main(path,out):
    start=time.perf_counter();groups,lineage=load(path);p=out/'receipt.json';r=json.loads(p.read_bytes());assert r['lineage']==lineage
    metrics={};m=r['model'];assert len(m['mean'])==len(m['scale'])==len(m['individual'])==15 and len(m['rms'])==len(m['pair'])==19
    for k,ps in groups.items():
        rows=r['rows'][k];assert len(rows)==len(ps)
        for i,(a,b) in enumerate(zip(rows,ps)):check_row(a,b,m,k=='test' and i<100)
        metrics[k]={a:metric(rows,a) for a in ('lexical','individual','pair')}
        metrics[k]['individual_labels_correct']=sum(((x>0)==bool(y) and x!=0) for row in rows for x,y in zip(row['individual'],[row['label'],1-row['label']]))
    thresholds={k:gate(r['rows']['cal'],k) for k in ('individual','pair')};assert thresholds==r['thresholds']
    gated={k:metric(r['rows']['test'],k,t) if t is not None else {'accepted':0,'correct':0} for k,t in thresholds.items()}
    n=len(groups['test']);ip=metrics['test']['individual']['correct']/n;pp=metrics['test']['pair']['correct']/n
    pg=gated['pair'];gates={'pair_accuracy':pp>=.6,'pair_gain':pp-ip>=.05,'calibrated':pg['correct']>=50 and pg['correct']/max(1,pg['accepted'])>=.9}
    a=r['rows']['test'][0];b=groups['test'][0];controls={}
    for label,obj,k,new in [('label',a,'label',1-a['label']),('orientation',a['reverse'],'pair',12345),('lineage',a['source'],0,'bad-hash'),('feature',a['a'],0,-100),('score',a['logits'],'pair',12345)]:
        old=obj[k];obj[k]=new
        try:check_row(a,b,m,True)
        except AssertionError:controls[label]=True
        else:controls[label]=False
        obj[k]=old
    old=thresholds['pair'];thresholds['pair']=.123
    controls['threshold']=thresholds!=r['thresholds'];thresholds['pair']=old
    assert all(controls.values())
    s={'groups':{k:len(v) for k,v in groups.items()},'lineage':lineage,'metrics':metrics,'thresholds':thresholds,'gated':gated,'gates':gates,'controls':controls,'audit_s':time.perf_counter()-start,'audit_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'receipt_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    (out/'summary.json').write_text(json.dumps(s,indent=2)+'\n');print(json.dumps(s,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('assets',type=Path);a.add_argument('out',type=Path);p=a.parse_args();main(p.assets,p.out)
