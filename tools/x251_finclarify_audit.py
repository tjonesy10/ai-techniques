"""Independent lexical transforms, source row lineage, score and decision audit."""
import argparse, collections, hashlib, json, math, re
from pathlib import Path

def canon(obj): return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def bucket(s): return int(digest(s),16)%5
def yr(s): return {m.group(0) for m in re.finditer(r'19[0-9]{2}|20[0-9]{2}',s) if (m.start()==0 or s[m.start()-1] not in '0123456789') and (m.end()==len(s) or s[m.end()] not in '0123456789')}
def rows(data):
    for doc in data:
        table=doc['table']['table']; ps=[e['text'] for e in sorted(doc['paragraphs'],key=lambda x:x['order'])]
        g=digest(canon([table,ps])); sy=yr(canon([table,ps])); turns=sorted(doc['questions'],key=lambda t:t['order'])
        for i,t in enumerate(turns):
            q=t['question']; prior=turns[max(0,i-2):i]; h=' '.join(p['question']+' '+(p['answer'] if type(p['answer']) is str else canon(p['answer'])) for p in prior)
            qy,hy=yr(q),yr(h); nums=[len(sy),len(qy),len(hy),len(sy.intersection(qy)),len(sy.intersection(hy)),len(q.split()),len(h.split()),len(table),len(table[0]) if table else 0,len(ps),len(prior)]
            yield {'id':t['uid'],'g':g,'q':q,'h':h,'n':nums,'y':int(t['req_clari']==False),'rule':int(len(sy)<=1 or len(qy|hy)>0)}
def abg_rows(data):
    k=collections.defaultdict(set)
    for t in data['data']:
        key,_,_=t['id'].rpartition('|')
        k[key].add((t['target_turn']['question'],t['ambiguity']))
    for key,values in k.items():
        if len(values)==1:
            q,l=next(iter(values))
            yield {'id':key,'g':key.rsplit('|',1)[0],'q':q,'y':int(l=='non_ambiguous')}
def score(r,m):
    z=m['intercept']; off=0
    for f in m['fields']:
        a=m['transforms'][f]; c=m['coef']
        if f=='n':
            z+=math.fsum((v-u)/s*c[off+i] for i,(v,u,s) in enumerate(zip(r[f],a['mean'],a['scale']))); off+=len(a['mean'])
        else:
            toks=re.findall(r'(?u)\b\w\w+\b',r[f].lower()); terms=toks+[' '.join(pair) for pair in zip(toks,toks[1:])]
            cv=collections.Counter(terms); w={a['vocab'][t]:(1+math.log(n))*a['idf'][a['vocab'][t]] for t,n in cv.items() if t in a['vocab']}
            norm=math.sqrt(math.fsum(v*v for v in w.values()))
            if norm: z+=math.fsum(v*c[off+i] for i,v in w.items())/norm
            off+=len(a['vocab'])
    assert off==len(m['coef'])
    return 1/(1+math.exp(-z))
def calibration(rs,m):
    sc=[(score(r,m),r['y']) for r in rs]; opts=[]
    for j in range(50,100):
        t=j/100; chosen=[y for p,y in sc if p>=t]
        if len(chosen)>=50 and sum(chosen)/len(chosen)>=.95: opts.append((len(chosen),t))
    return max(opts)[1] if opts else None
def audit(train,val,abg,models,rec):
    vr=list(rows(val)); tr=list(rows(train)); ar=list(abg_rows(abg)); banned={r['g'] for r in vr}; ft=[r for r in tr if r['g'] not in banned and bucket(r['g'])==0]; ct=[r for r in ar if bucket(r['g'])==0]
    assert set(rec)=={r['id'] for r in vr} and len(rec)==len(vr)
    for k,m in models.items(): assert calibration(ct if k=='transfer' else ft,m)==m['threshold']
    decisions=collections.defaultdict(collections.Counter); scores=0
    for row in vr:
        rr=rec[row['id']]
        assert (rr['truth'],rr['group'])==(row['y'],row['g'])
        expected={'route_all':1,'year_rule':row['rule']}
        assert set(rr['scores'])==set(models)
        for k,m in models.items():
            p=score(row,m); assert abs(p-rr['scores'][k])<1e-10
            scores+=1; expected[k]=int(p>=.5); t=m['threshold']; expected[k+'_cal']=int(t is not None and p>=t)
        assert rr['pred']==expected
        for k,p in expected.items(): decisions[k][f'{row["y"]}:{p}']+=1
    return {'score_checks':scores,'decisions':len(vr)*len(expected),'confusions':decisions,'calibration_score_checks':3*len(ft)+len(ct),'validation_rows':len(vr)}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('train');p.add_argument('val');p.add_argument('abg');p.add_argument('out');a=p.parse_args(); tr,va,ab=[json.loads(Path(p).read_text()) for p in (a.train,a.val,a.abg)]; out=Path(a.out); models=json.loads((out/'models.json').read_text()); rec=json.loads((out/'receipts.json').read_text())
    result=audit(tr,va,ab,models,rec)
    # Check independent row-level rejection, independent of expensive rescoring.
    from copy import deepcopy
    key=next(iter(rec)); row=next(r for r in rows(va) if r['id']==key)
    def check(rr):
        assert (rr['truth'],rr['group'])==(row['y'],row['g'])
        assert set(rr['scores'])==set(models)
        ex={'route_all':1,'year_rule':row['rule']}
        for k,m in models.items():
            p=score(row,m); assert abs(p-rr['scores'][k])<1e-10
            ex[k]=int(p>=.5); t=m['threshold'];ex[k+'_cal']=int(t is not None and p>=t)
        assert rr['pred']==ex
    check(rec[key]); controls=0
    for field,sub,value in [('truth',None,1-rec[key]['truth']),('group',None,'fake'),('scores','source',-1),('pred','route_all',0),('pred','year_rule',1-rec[key]['pred']['year_rule']),('pred','source_cal',1-rec[key]['pred']['source_cal'])]:
        r=deepcopy(rec[key])
        if sub is None:r[field]=value
        else:r[field][sub]=value
        try:check(r)
        except AssertionError:controls+=1
    assert controls==6; result['controls_rejected']=controls;print(json.dumps(result,sort_keys=True))
