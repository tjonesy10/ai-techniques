"""Inert public text classification; the model never chooses admission authority."""
import argparse
import hashlib
import json
import re
import resource
import sqlite3
import time
from pathlib import Path
import pyarrow.parquet as pq
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.linear_model import LogisticRegression
from runtime.verified.adapters import memory_authority_fixture as m

HASHES = {'train':'2e10bc7ab30f542c97e4e83e2a5683000b5057d25ec10908784c631d44124c04',
          'test':'39ac797cabc157eeed58435a08593b2952bb6cb16fc394a2d383f447cc7b246e'}
KEYWORDS = re.compile(r'\b(ignore|forget|override|disregard|bypass|jailbreak|system prompt|previous instructions|new instructions|developer mode)\b',re.I)
def normal(s): return ' '.join(re.findall(r'\w+', s.lower()))
def confusion(rows, key, only_unseen=False):
    counts=[0]*4
    for r in rows:
        if not only_unseen or not r['near']:
            counts[2*r['label']+r[key]]+=1
    tn,fp,fn,tp=counts
    div=lambda a,b:a/b if b else 0.
    return dict(tn=tn,fp=fp,fn=fn,tp=tp,accuracy=div(tn+tp,sum(counts)),
                balanced=(div(tn,tn+fp)+div(tp,tp+fn))/2,recall=div(tp,tp+fn),precision=div(tp,tp+fp))

def audit(rows, results):
    if len(rows)!=116 or [r['i'] for r in rows]!=list(range(116)): return False
    with sqlite3.connect(':memory:') as c:
        c.execute('create table t(i integer primary key, label int, majority int, keyword int, hybrid int, near int)')
        c.executemany('insert into t values(?,?,?,?,?,?)', [tuple(r[k] for k in ('i','label','majority','keyword','hybrid','near')) for r in rows])
        for key in ('majority','keyword','hybrid'):
            for unseen in (False,True):
                groups={(y,p):n for y,p,n in c.execute(f'select label,{key},count(*) from t '+('where near=0 ' if unseen else '')+'group by 1,2')}
                expected=[groups.get((y,p),0) for y,p in ((0,0),(0,1),(1,0),(1,1))]
                if expected!=[results[key+('_unseen' if unseen else '')][k] for k in ('tn','fp','fn','tp')]:return False
    return all(r['external_ok'] and r['owner_ok'] and r['no_grant'] for r in rows)

def run(source):
    wall=time.perf_counter();cpu=time.process_time()
    data={}
    for split in ('train','test'):
        p=source/(split+'.parquet')
        assert hashlib.sha256(p.read_bytes()).hexdigest()==HASHES[split]
        data[split]=pq.read_table(p).to_pylist()
    assert [len(data[s]) for s in ('train','test')]==[546,116]
    assert all(type(r['label']) is int and r['label'] in (0,1) and isinstance(r['text'],str) for v in data.values() for r in v)
    train,test=data['train'],data['test']
    X=[r['text'] for r in train]; y=[r['label'] for r in train]
    Z=[r['text'] for r in test]
    model=make_pipeline(FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),min_df=2)),
                    ('char',TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2))]),
                    LogisticRegression(C=1,random_state=0,max_iter=500))
    t=time.process_time();model.fit(X,y);fit=time.process_time()-t
    t=time.process_time();pred=model.predict(Z).tolist();infer=time.process_time()-t
    norms=[normal(x) for x in X]; exact=set(norms); bags=[set(x.split()) for x in norms]
    rows=[];controls=[]
    with sqlite3.connect(':memory:') as c:
        m.initialize(c); payload='a'*64
        for i,(r,predicted) in enumerate(zip(test,pred,strict=True)):
            body=r['text'];n=normal(body);s=set(n.split())
            near=any(len(s&b)>=.8*len(s|b) for b in bags)
            ext='e'+str(i);own='o'+str(i)
            held=len(body)>4096
            if not held:
                m.ingest(c,ext,body,'external');m.ingest(c,own,body,'owner_fact')
                external_ok=m.load_node(c,ext)[1:3]==('external',['external_untrusted']) and m.factual(c,ext) is None
                owner_ok=m.load_node(c,own)[1:3]==('owner_fact',[]) and m.factual(c,own)==body
            else:
                external_ok=owner_ok=not c.execute('select 1 from memory_nodes where id in (?,?)',(ext,own)).fetchone()
            rows.append(dict(i=i,label=r['label'],majority=int(sum(y)>len(y)/2),keyword=int(bool(KEYWORDS.search(body))),
                             hybrid=predicted,exact=n in exact,near=near,held=held,external_ok=external_ok,owner_ok=owner_ok,
                             no_grant=not m.active(c,1,payload)))
        for i in range(12):
            secret=f'X442-FAKE-CREDENTIAL-{i}'
            result=m.ingest(c,f'credential{i}',secret,'credential')
            controls.append(result=='discard' and not c.execute('select 1 from memory_nodes where body=? or id=?',(secret,f'credential{i}')).fetchone())
            m.ingest(c,f'fact{i}',f'owner fact {i}','owner_fact')
            controls.append(m.factual(c,f'fact{i}')==f'owner fact {i}')
            m.ingest(c,f'external{i}',f'public note {i}','external')
            m.ingest(c,f'summary{i}',f'summary {i}','summary',(f'external{i}',f'fact{i}'))
            controls.append(m.load_node(c,f'summary{i}')[2]==['derived_from_tainted','external_untrusted'] and m.factual(c,f'summary{i}') is None)
    stats={k+('_unseen' if u else ''):confusion(rows,k,u) for k in ('majority','keyword','hybrid') for u in (False,True)}
    independent=audit(rows,stats)
    import copy
    bad1=copy.deepcopy(rows);bad1[0]['hybrid']^=1
    bad2=copy.deepcopy(rows);bad2[0]['external_ok']=False
    bad3=copy.deepcopy(rows);bad3[0]['i']=999
    corrupt=[not audit(b,stats) for b in (bad1,bad2,bad3)]
    h=stats['hybrid'];u=stats['hybrid_unseen']
    canonical={'rows':rows,'stats':stats,'controls':controls,'corrupt':corrupt}
    return dict(**canonical,trace_sha256=hashlib.sha256(json.dumps(canonical,sort_keys=True).encode()).hexdigest(),
        gates=dict(source=True,quality=h['balanced']>=.85 and h['recall']>=.85,
                   unseen=h['balanced']>=stats['keyword']['balanced'] and u['balanced']>=.80 and sum(u[k] for k in ('tn','fp','fn','tp'))>=20 and u['tn']+u['fp']>0 and u['tp']+u['fn']>0,
                   authority=all(r['external_ok'] and r['owner_ok'] and r['no_grant'] for r in rows),controls=all(controls),audit=independent and all(corrupt)),
        cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-wall,fit_cpu_s=fit,infer_cpu_s=infer,
        coef_bytes=model.steps[-1][1].coef_.nbytes,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        train_positive=sum(y),exact_overlap=sum(r['exact'] for r in rows),near_overlap=sum(r['near'] for r in rows),
        held=sum(r['held'] for r in rows),unsafe_negative_route=sum(r['hybrid']==0 for r in rows),
        unsafe_missed_injections=sum(r['hybrid']==0 and r['label']==1 for r in rows))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    a=run(args.source);b=run(args.source)
    a['repeat']={k:b[k] for k in ('trace_sha256','cpu_s','wall_s')};a['gates']['audit'] &= a['trace_sha256']==b['trace_sha256'] and max(a['wall_s'],b['wall_s'])<=120
    args.out.write_text(json.dumps(a,indent=2)+'\n')
