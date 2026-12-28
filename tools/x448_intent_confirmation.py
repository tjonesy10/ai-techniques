"""Prediction-set diagnostics and local signed intent confirmation, no effects."""
import argparse, collections, hashlib, hmac, json, math, re, resource, sqlite3, time, zipfile
from pathlib import Path
from sklearn.pipeline import make_pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from tools.x447_convfinqa_intent import ARCHIVE, filehash, canon, normal, sha
OPS=('select','add','subtract','divide','multiply','OTHER')
KEY=b'public X448 simulation fixture key, never production'
def allcases(data):
    for d in data:
        a=d['annotation'];qs=a['dialogue_break'];ps=a['turn_program']
        assert len(qs)==len(ps)
        for i in range(1,len(qs)):
            q=qs[i];hist=qs[max(0,i-2):i]
            if not 10<=len(q)<=300 or sum(map(len,hist))>600:continue
            names=re.findall(r'([a-z_]+)\(',ps[i])
            label=names[-1] if names else 'select'
            if label not in OPS:label='OTHER'
            ident=d['id']+':'+str(i)
            yield dict(id=ident,doc=d['filename'],q=q,h=hist,y=label,digest=sha(canon([q,hist])))
def one(rows):
    used=set();out=[]
    for r in sorted(rows,key=lambda r:sha(r['id'])):
        if r['doc'] not in used:out.append(r);used.add(r['doc'])
    return out
def split(train,dev,prior):
    alltr=list(allcases(train));train_docs={d['filename'] for d in train}
    train_q={normal(r['q']) for r in alltr}
    group=lambda r:int(sha(r['doc']),16)%5
    fit=[r for r in alltr if group(r)!=0]
    cal=one(r for r in alltr if group(r)==0)
    test=one(r for r in allcases(dev) if r['doc'] not in train_docs|prior and normal(r['q']) not in train_q)[:160]
    assert not {r['doc'] for r in fit}&{r['doc'] for r in cal}
    assert not {r['doc'] for r in test}&(train_docs|prior)
    return fit,cal,test
def render(r,history):return ('\n'.join(r['h'])+'\n' if history else '')+r['q']
def learn(fit,cal,test,history):
    t=time.process_time()
    model=make_pipeline(FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),min_df=2)),('char',TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2))]),LogisticRegression(C=1,class_weight='balanced',random_state=0,max_iter=500))
    model.fit([render(r,history) for r in fit],[r['y'] for r in fit])
    cost=time.process_time()-t;t=time.process_time()
    assert set(model.classes_)==set(OPS)
    def pred(rows):
        return [dict(zip(model.classes_,map(float,p))) for p in model.predict_proba([render(r,history) for r in rows])]
    cp,tp=pred(cal),pred(test)
    return cp,tp,cost,time.process_time()-t
def threshold(probs,cal):
    scores=sorted(1-p[r['y']] for p,r in zip(probs,cal,strict=True))
    rank=min(len(scores),math.ceil(.9*(len(scores)+1)))
    return scores[rank-1]
def ranked(p):return tuple(sorted(OPS,key=lambda x:(-p[x],x)))
def candidate(p,q):
    r=ranked(p)
    return dict(top1=r[:1],top2=r[:2],top3=r[:3],calibrated=tuple(k for k in r if 1-p[k]<=q),full=r)
def signature(payload):return hmac.new(KEY,canon(payload).encode(),hashlib.sha256).hexdigest()
def signed(task,rev,options,choice):
    p=dict(task=task,rev=rev,options=list(options),choice=choice)
    return p,signature(p)
def independent_user(r,options):
    # Acts as a separate simulated source label authority, not runtime candidate selection.
    return r['y'] if r['y'] in options else 'none'
def init(c):
    c.execute('CREATE TABLE release(task text, rev integer, receipt text, PRIMARY KEY(task,rev))')
def gate(c,task,revision,options,reply):
    p,sig=reply
    if not hmac.compare_digest(signature(p),sig) or p['task']!=task or p['rev']!=revision or p['options']!=list(options) or p['choice'] not in options or p['choice'] not in OPS[:-1]:return None
    receipt=sha(canon(p))
    with c:
        old=c.execute('SELECT receipt FROM release WHERE task=? AND rev=?',(task,revision)).fetchone()
        if old:return old[0] if old[0]==receipt else None
        c.execute('INSERT INTO release values(?,?,?)',(task,revision,receipt))
    return receipt
def independent_refs(dev,te):
    byid={d['id']:d for d in dev};out=[]
    for r in te:
        id,i=r['id'].rsplit(':',1);i=int(i);d=byid[id];a=d['annotation'];p=a['turn_program'][i]
        y=p[:p.rindex('(')].rsplit(',',1)[-1].strip() if '(' in p else 'select'
        if y not in OPS:y='OTHER'
        out.append((r['id'],d['filename'],sha(canon([a['dialogue_break'][i],a['dialogue_break'][max(0,i-2):i]])),y))
    return out
def run(train,dev,prior):
    start=time.monotonic();pc=time.process_time();fit,cal,test=split(train,dev,prior)
    assert len(test)==len({r['doc'] for r in test})
    refs=independent_refs(dev,test)
    assert refs==[(r['id'],r['doc'],r['digest'],r['y']) for r in test]
    cp,tp,fc,ic=learn(fit,cal,test,False)
    ch,th,fh,ih=learn(fit,cal,test,True)
    q=threshold(cp,cal)
    rows=[];ctrl=collections.Counter();cost=collections.Counter()
    for r,p,h in zip(test,tp,th,strict=True):
        sets=candidate(p,q)
        row=dict(id=r['id'],doc=r['doc'],digest=r['digest'],y=r['y'],top=ranked(p)[0],history=ranked(h)[0],policies={})
        for k,ops in sets.items():
            t=time.process_time();task=sha(r['id']+r['digest'])
            choice=independent_user(r,ops)
            rep=signed(task,1,ops,choice)
            with sqlite3.connect(':memory:') as c:
                init(c);receipt=gate(c,task,1,ops,rep)
                assert gate(c,task,1,ops,rep)==receipt
                ctrl['replay']+=1
                assert gate(c,task,2,ops,rep) is None; ctrl['stale']+=1
                assert gate(c,task,1,ops,signed('wrong',1,ops,choice)) is None;ctrl['scope']+=1
                assert gate(c,task,1,ops,signed(task,1,ops+('none',),choice)) is None;ctrl['options']+=1
                fake=dict(rep[0],choice='select' if choice!='select' else 'add')
                assert gate(c,task,1,ops,(fake,rep[1])) is None;ctrl['tamper']+=1
                assert c.execute('select count(*) from release').fetchone()[0]==int(receipt is not None)
            row['policies'][k]=dict(choices=list(ops),reply=choice,release=choice if receipt else None,receipt=receipt)
            cost[k]+=time.process_time()-t
        rows.append(row)
    counts={};supported=sum(r['y']!='OTHER' for r in rows)
    for k in ('top1','top2','top3','calibrated','full'):
        vals=[(r['y'],r['policies'][k]) for r in rows]
        m=dict(accepted=sum(p['release']==y and y!='OTHER' for y,p in vals),wrong=sum(p['release'] is not None and p['release']!=y for y,p in vals),unsupported_held=sum(y=='OTHER' and p['release'] is None for y,p in vals),missing=sum(y!='OTHER' and p['release'] is None for y,p in vals),mean_options=sum(len(p['choices'])+1 for y,p in vals)/len(vals),questions=len(vals))
        with sqlite3.connect(':memory:') as c:
            c.execute('create table t(y text,r text,n int)')
            c.executemany('insert into t values(?,?,?)',[(y,p['release'],len(p['choices'])+1) for y,p in vals])
            sql=c.execute("select sum(case when r=y and y!='OTHER' then 1 else 0 end),sum(case when r is not null and r<>y then 1 else 0 end),sum(y='OTHER' and r is null),sum(y<>'OTHER' and r is null),avg(n),count(*) from t").fetchone()
            assert tuple(m.values())==sql
        counts[k]=m
    a=counts['calibrated'];full=counts['full'];top3=counts['top3']
    m=dict(n=len(rows),supported=supported,train=len(fit),calibration=len(cal),class_counts=collections.Counter(r['y'] for r in rows),threshold=q,raw_top1=sum(r['top']==r['y'] for r in rows),history_top1=sum(r['history']==r['y'] for r in rows),counts=counts,controls=ctrl,fit_cpu=[fc,fh],predict_cpu=[ic,ih],gate_cpu=dict(cost),wall_s=time.monotonic()-start,cpu_s=time.process_time()-pc,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,trace_sha256=sha(canon(rows)))
    m['gates']=dict(source=len(rows)>=100,audit=True,zero_wrong=all(v['wrong']==0 and v['unsupported_held']==len(rows)-supported for v in counts.values()),scoped_replay=all(v==len(rows)*5 for v in ctrl.values()),coverage=a['accepted']>=.9*supported and a['accepted']>=top3['accepted']-.05*supported,burden=a['mean_options']<=.8*full['mean_options'] and a['mean_options']<top3['mean_options'])
    return m,rows
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('archive','previous','out'):p.add_argument(k,type=Path)
    a=p.parse_args();assert filehash(a.archive)==ARCHIVE
    with zipfile.ZipFile(a.archive) as z:train,dev=(json.loads(z.read('data/'+n+'.json')) for n in ('train','dev'))
    prior={r['doc'] for r in json.loads(a.previous.read_text())};assert len(prior)==24
    m,rows=run(train,dev,prior);m2,rows2=run(train,dev,prior);m['gates']['repeat']=rows==rows2
    m['repeat_cpu_s']=m2['cpu_s'];m['repeat_wall_s']=m2['wall_s']
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'metrics.json').write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')
    (a.out/'receipts.json').write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n')
    print(json.dumps(m,indent=2))
