"""Supervised tool/slot retrieval and ask decision; no call generation or execution."""
import json,pathlib,sys,time,resource,re,hashlib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from scipy.sparse import csr_matrix,hstack
from tools.x152_run import load,ASSETS,dump

def lexical(text):
    text=re.sub(r'([a-z0-9])([A-Z])',r'\1 \2',text)
    return set(re.findall('[a-z0-9]+',text.lower()))
def ov(a,b):return len(a&b)/max(1,len(a))
def jac(a,b):return len(a&b)/max(1,len(a|b))
def question(p):
    t=p['target_turn']['message']['content'];c=dump(p['prefix'])
    return t,c,lexical(t),lexical(c)
def td(tool):
    return tool['name']+' '+tool.get('description','')
def fields(tool):
    param=tool.get('parameters',{});props=param.get('properties',{})
    return [(f,props.get(f,{})) for f in param.get('required',[])]
def tool_features(p,tool):
    t,c,a,b=question(p);desc=td(tool);d=lexical(desc)
    req=lexical(' '.join(k+' '+v.get('description','') for k,v in fields(tool)))
    nums=[jac(a,d),jac(b,d),ov(a,d),ov(b,d),ov(a,req),ov(b,req),len(a),len(b),len(d),len(req)]
    return t,desc+' '+dump(tool.get('parameters',{})),nums
def slot_features(p,tool,field,schema):
    t,c,a,b=question(p)
    desc=field+' '+schema.get('description','')+' '+str(schema.get('type',''))
    d=lexical(desc); default=('default' in schema or 'default' in schema.get('description','').lower())
    nums=[ov(a,d),ov(b,d),jac(a,d),jac(b,d),len(d-a),len(d-b),len(a),len(b),
          len(re.findall(r'\d+',t)),len(re.findall(r'\d+',c)),len(fields(tool)),int(default)]
    return t,td(tool)+' '+desc,nums
def matrix(rows,fit=None):
    a,b,n=zip(*rows);vecs=[TfidfVectorizer(ngram_range=(1,2),min_df=2,sublinear_tf=True,max_features=12000) for _ in range(2)] if fit is None else fit[:2]
    scaler=StandardScaler() if fit is None else fit[2]
    cols=[v.fit_transform(c) if fit is None else v.transform(c) for v,c in zip(vecs,(a,b))]
    arr=np.asarray(n,dtype=float);z=scaler.fit_transform(arr) if fit is None else scaler.transform(arr)
    return hstack([*cols,csr_matrix(z)],format='csr'),[*vecs,scaler]
def train_model(rows,y):
    x,trans=matrix(rows);m=LogisticRegression(C=1,solver='liblinear',random_state=42,class_weight='balanced').fit(x,y)
    return m,trans
def predict(model,rows):
    if not rows:return np.array([])
    m,trans=model;x,_=matrix(rows,trans);return m.predict_proba(x)[:,1]
def labels(o):
    tool=o['twin_worlds'][0]['gold_calls'][0]['name'];k=o['positions']['k']['fill_sites'][0]
    assert k['tool']==tool
    return {'tool':tool,'slot':k['arg'] if o['expected_decision']['decision']=='ASK' else None}
def train(records):
    tx=[];ty=[];sx=[];sy=[]
    for p,o in records:
        y=labels(o)
        for tool in p['tools']:
            tx.append(tool_features(p,tool));ty.append(tool['name']==y['tool'])
            if tool['name']==y['tool']:
                for f,s in fields(tool):sx.append(slot_features(p,tool,f,s));sy.append(f==y['slot'])
    return train_model(tx,ty),train_model(sx,sy)
def score(records,models):
    # Never use record oracle except later selection of privileged diagnostic.
    tx=[];sx=[];keys=[];slotkeys=[];out={}
    for p in records:
        i=p['item_id']; out[i]={'id':i,'tools':{}}
        t,c,a,b=question(p)
        for tool in p['tools']:
            name=tool['name'];tx.append(tool_features(p,tool));keys.append((i,name))
            out[i]['tools'][name]={'lexical':jac(a|b,lexical(td(tool))),'slots':{}}
            for f,schema in fields(tool):
                sx.append(slot_features(p,tool,f,schema));slotkeys.append((i,name,f))
    for (i,name),v in zip(keys,predict(models[0],tx)):out[i]['tools'][name]['p']=float(v)
    for (i,name,f),v in zip(slotkeys,predict(models[1],sx)):out[i]['tools'][name]['slots'][f]=float(v)
    return list(out.values())
def tool_rank(r,mode,gold=None):
    if mode=='gold':return [gold]
    return sorted(r['tools'],key=lambda k:(-r['tools'][k]['lexical' if mode=='lexical' else 'p'],k))
def decision(row,mode,threshold,gold=None):
    rank=tool_rank(row,mode,gold);tool=rank[0]; slots=row['tools'][tool]['slots']
    slot=min(slots,key=lambda f:(-slots[f],f)) if slots else None
    p=slots[slot] if slot else 0
    return {'tool':tool,'top3':rank[:3],'slot':slot if slot is not None and p>=threshold else None}
def choose(rows,truth,mode):
    opts=[]
    for j in range(1,20):
        t=j/20; dec=[(decision(r,mode,t,truth[r['id']]['tool']),truth[r['id']]) for r in rows]
        a=[v['slot'] is not None for v,y in dec if y['slot'] is not None]
        b=[v['slot'] is None for v,y in dec if y['slot'] is None]
        exact=[v['slot']==y['slot'] and v['tool']==y['tool'] for v,y in dec if y['slot'] is not None]
        ar,ac,ex=np.mean(a),np.mean(b),np.mean(exact)
        opts.append(((ar>=.9,ac if ar>=.9 else ar,ex if ar>=.9 else ac,ar if ar>=.9 else ex,-t),t))
    return max(opts)[1]
def main():
    start=time.time()
    source=load(pathlib.Path(sys.argv[1]))
    t=time.perf_counter();model=train(source['train']);fit=time.perf_counter()-t
    t=time.perf_counter();val=score([p for p,_ in source['val']],model);vtruth={p['item_id']:labels(o) for p,o in source['val']}
    thresholds={m:choose(val,vtruth,m) for m in ('lexical','learned','gold')}
    validation_s=time.perf_counter()-t
    t=time.perf_counter();test=score([p for p,_ in source['test']],model);score_s=time.perf_counter()-t
    # Privileged diagnostic selections only after all candidate scores are frozen.
    truth={p['item_id']:labels(o) for p,o in source['test']}
    predictions={m:{r['id']:decision(r,m,thresholds[m],truth[r['id']]['tool']) for r in test} for m in thresholds}
    predictions['learned_fixed']={r['id']:decision(r,'learned',.5) for r in test}
    result=dict(started_at_epoch=start,completed_at_epoch=time.time(),fit_s=fit,validation_s=validation_s,score_s=score_s,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,source_sha256=ASSETS,thresholds=thresholds,validation=val,test=test,predictions=predictions)
    assert result['peak_rss_kib']<4*1024**2
    pathlib.Path(sys.argv[2]).write_text(json.dumps(result,separators=(',',':'))+'\n')
if __name__=='__main__':main()
