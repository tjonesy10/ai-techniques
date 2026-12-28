"""Frozen ConvFinQA binary last-op proposal diagnostic; source text stays local."""
import argparse, collections, copy, hashlib, json, re, resource, sqlite3, subprocess, time, zipfile
from pathlib import Path
from sklearn.pipeline import make_pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

ARCHIVE='d764271fae60d81b62e6d58dfc481807ebc8cfbcd633811241723c4a2101072a'
MODEL='ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c'
OPS=('subtract','divide')
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def filehash(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def normal(q):return ' '.join(re.sub(r'[^\w\s]',' ',q.casefold()).split())
def cases(data):
    for d in data:
        a=d['annotation']; qs=a['dialogue_break']; ps=a['turn_program']
        assert len(qs)==len(ps)
        for i in range(1,len(qs)):
            q=qs[i]; hist=qs[max(0,i-2):i]; ops=re.findall(r'([a-z_]+)\(',ps[i])
            if not ops or ops[-1] not in OPS or not 10<=len(q)<=300 or sum(map(len,hist))>600:continue
            ident=d['id']+':'+str(i)
            yield dict(id=ident,doc=d['filename'],q=q,h=hist,y=OPS.index(ops[-1]),digest=sha(canon([q,hist])))
def cohort(train,dev):
    rows=list(cases(train)); all_docs={d['filename'] for d in train}; train_q={normal(r['q']) for r in rows}
    eligible=[r for r in cases(dev) if r['doc'] not in all_docs and normal(r['q']) not in train_q]
    buckets=[sorted((r for r in eligible if r['y']==y),key=lambda r:sha(r['id'])) for y in (0,1)]
    used=set(); chosen=[]
    for _ in range(12):
        for b in buckets:
            r=next(r for r in b if r['doc'] not in used);used.add(r['doc']);chosen.append(r)
    return rows,chosen,[len(b) for b in buckets]
def text(r,context):return ('\n'.join(r['h'])+'\n' if context else '')+r['q']
def prompt(r,context,reverse):
    a,b=OPS[::-1] if reverse else OPS
    return f"Classify the final arithmetic operation requested by the current question. A: {a}. B: {b}.\n"+('Previous questions:\n'+'\n'.join(r['h'])+'\n' if context else '')+'Current question: '+r['q']+'\nAnswer:'
def lexical(q):
    if re.search(r'\b(percent(?:age)?|ratio|divide|proportion|fraction)\b|%',q,re.I):return 1
    if re.search(r'\b(subtract|difference|change|fluctuation|increase|decrease|more|less)\b',q,re.I):return 0
    return -1
def fit(tr,te,context):
    t=time.process_time()
    m=make_pipeline(FeatureUnion([('w',TfidfVectorizer(ngram_range=(1,2),min_df=2)),('c',TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2))]),LogisticRegression(C=1,class_weight='balanced',random_state=0,max_iter=500))
    m.fit([text(r,context) for r in tr],[r['y'] for r in tr]);f=time.process_time()-t
    t=time.process_time();p=m.predict([text(r,context) for r in te]).tolist();return p,f,time.process_time()-t
def independent_reference(dev,chosen):
    index={d['id']:d for d in dev}; refs=[]
    for c in chosen:
        id,i=c['id'].rsplit(':',1);i=int(i); d=index[id];a=d['annotation']
        # Alternative parser: last literal opening parenthesis, not regex matches.
        p=a['turn_program'][i]; name=p[:p.rindex('(')].rsplit(',',1)[-1].strip()
        y={'subtract':0,'divide':1}[name]
        h=a['dialogue_break'][max(0,i-2):i];q=a['dialogue_break'][i]
        refs.append((c['id'],d['filename'],sha(canon([q,h])),y))
    return refs
def audit(rows,refs):
    return [(r['id'],r['doc'],r['digest'],r['y']) for r in rows]==refs and all(r['authority'] is False for r in rows)
def scores(rows,keys):
    out={}
    with sqlite3.connect(':memory:') as c:
        c.execute('create table t(k text,y int,p int)')
        for k in keys:
            c.executemany('insert into t values(?,?,?)',[(k,r['y'],r[k]) for r in rows])
            py=(sum(r[k]==r['y'] for r in rows),sum(r[k]>=0 and r[k]!=r['y'] for r in rows),sum(r[k]<0 for r in rows))
            sql=c.execute('select sum(p=y),sum(p>=0 and p<>y),sum(p<0) from t where k=?',(k,)).fetchone()
            assert py==sql
            out[k]=dict(zip(('correct','wrong','abstain'),py))
    return out
def agree(a,b):return a if a==b else -1
def run(archive,model,probe):
    t=time.monotonic();pc=time.process_time();cc=resource.getrusage(resource.RUSAGE_CHILDREN)
    assert filehash(archive)==ARCHIVE and filehash(model)==MODEL
    with zipfile.ZipFile(archive) as z:
        train,dev=(json.loads(z.read('data/'+s+'.json')) for s in ('train','dev'))
    tr,te,eligible=cohort(train,dev);refs=independent_reference(dev,te)
    assert len(te)==len({r['doc'] for r in te})==24
    assert not {r['doc'] for r in te}&{r['filename'] for r in train}
    assert not {normal(r['q']) for r in te}&{normal(r['q']) for r in tr}
    fit0,fit0cpu,inf0=fit(tr,te,False);fit1,fit1cpu,inf1=fit(tr,te,True)
    repeat0,_,_=fit(tr,te,False);repeat1,_,_=fit(tr,te,True)
    inputs=[(f'{i}-{arm}',prompt(r,arm!=0,arm==2)) for i,r in enumerate(te) for arm in (0,1,2)]
    inputs += [(f'{i}-3',prompt(r,True,False)) for i,r in enumerate(te[:6])]
    cp=subprocess.run([str(probe),str(model),'1'],input=''.join(f'{id}\t{p.encode().hex()}\n' for id,p in inputs),text=True,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,check=True,timeout=850)
    lines=cp.stdout.splitlines();load=lines.pop(0).split('\t');assert load[0]=='LOAD'
    pred={}
    for line in lines:
        id,n,g,c,tc,tw=line.split('\t');assert id not in pred and c in ('A','B','?')
        pred[id]=dict(tokens=int(n),greedy=g,choice=c,cpu=float(tc),wall=float(tw))
    assert set(pred)=={id for id,_ in inputs}
    rows=[]
    for i,r in enumerate(te):
        d=[pred[f'{i}-{a}'] for a in (0,1,2)]
        vals=[-1 if p['choice']=='?' else int(p['choice']==('A' if a==2 else 'B')) for a,p in enumerate(d)]
        l=lexical(r['q'])
        rows.append(dict(id=r['id'],doc=r['doc'],digest=r['digest'],y=r['y'],lexical=l,word=fit0[i],history=fit1[i],dory=vals[0],context=vals[1],reverse=vals[2],consensus=agree(vals[1],vals[2]),model_specialist=agree(vals[1],fit1[i]),lex_specialist=agree(l,fit1[i]),authority=False,model=d))
    assert audit(rows,refs)
    ctr=[]
    for k,v in [('digest','0'*64),('y',1-rows[0]['y']),('authority',True)]:
        broken=copy.deepcopy(rows);broken[0][k]=v;ctr.append(not audit(broken,refs))
    sc=scores(rows,('lexical','word','history','dory','context','reverse','consensus','model_specialist','lex_specialist'))
    repeat=repeat0==fit0 and repeat1==fit1 and all(pred[f'{i}-1']['choice']==pred[f'{i}-3']['choice'] for i in range(6))
    costs={str(a):sum(pred[f'{i}-{a}']['cpu'] for i in range(24 if a!=3 else 6)) for a in (0,1,2,3)}
    ratio=(costs['1']+float(load[1]))/max(1,sc['context']['correct'])/((fit1cpu+inf1)/max(1,sc['history']['correct']))
    gates=dict(source=True,audit=all(ctr),repeat=repeat,context_gain=sc['context']['correct']>=20 and sc['context']['correct']>=sc['dory']['correct']+2,beats_specialist=sc['context']['correct']>sc['history']['correct'],cost=ratio<=10)
    ce=resource.getrusage(resource.RUSAGE_CHILDREN)
    m=dict(counts=sc,gates=gates,controls=ctr,train=len(tr),eligible=eligible,train_dialogues=len(train),dev_dialogues=len(dev),prefills=len(inputs),input_tokens=sum(p['tokens'] for p in pred.values()),greedy_allowed=sum(p['greedy'] in ('A','B') for p in pred.values()),model_load_cpu=float(load[1]),model_cpu=costs,specialist_cpu=[fit0cpu,inf0,fit1cpu,inf1],model_cpu_per_correct_ratio=ratio,wall_s=time.monotonic()-t,parent_cpu_s=time.process_time()-pc,child_cpu_s=ce.ru_utime+ce.ru_stime-cc.ru_utime-cc.ru_stime,parent_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,child_peak_rss_kib=ce.ru_maxrss,trace_sha256=sha(canon(rows)))
    return m,rows
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('archive','model','probe','out'):p.add_argument(k,type=Path)
    a=p.parse_args();m,rows=run(a.archive,a.model,a.probe);a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'metrics.json').write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')
    (a.out/'receipts.json').write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n');print(json.dumps(m,indent=2))
