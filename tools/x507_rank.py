"""Local calculation decision benchmark. Source text and fitted weights stay local."""
from collections import Counter
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, math, re, resource, sys, time, xml.etree.ElementTree as ET
import numpy as np
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LogisticRegression
from x506_calculation import PIN, NUM, OPS, sha, calc, build as old_build, lexical

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'runs/X507-heldout-001'
HOLDOUT={'http://www.commoncoresheets.com','http://www.mathplayground.com'}
OPS_LIST=list(OPS.values())
TOK=re.compile(r'\d+|[a-z]+')
def cohort(file):
    raw=file.read_bytes()
    assert sha(raw)==PIN and b'<!DOCTYPE' not in raw
    old=old_build(file)
    excluded={r['template'] for r in old}; ids={r['id'] for r in old}
    rows=[]; seen=set()
    for p in sorted(ET.fromstring(raw).findall('.//Problem'),key=lambda p:p.get('ID')):
        ident=p.get('ID'); body=p.findtext('Body','').strip();q=p.findtext('Question','').strip()
        formula=re.fullmatch(r'\s*(\d+)\s*([+*/-])\s*(\d+)\s*=\s*(\d+)\s*',p.findtext('Formula',''))
        if not formula:continue
        a,s,b,y=formula.groups();a,b,y=map(int,(a,b,y));op=OPS[s]
        nums=list(dict.fromkeys(map(int,NUM.findall(body+' '+q))))
        template=sha(re.sub(r'\d+','#',re.sub(r'\s+',' ',(body+' '+q).lower())))
        answer=re.match(r'^\s*(\d+)(?:\s|$)',p.findtext('Answer',''))
        if ident in ids or template in excluded or template in seen or not answer or int(answer[1])!=y or a==b or not {a,b}<=set(nums) or not 2<=len(nums)<=5 or max(*nums,y)>999999 or op=='div' and b==0 or calc(op,a,b)!=y:continue
        seen.add(template)
        i,j=nums.index(a),nums.index(b)
        if op in ('add','mul'):i,j=sorted((i,j))
        src=p.get('Source','')
        n=int(sha('X507:'+ident),16)%10
        split='test' if src in HOLDOUT else 'fit' if n<=6 else 'tune' if n==7 else 'cal'
        rows.append(dict(id=ident,body=body,question=q,nums=nums,gold=(op,i,j),y=y,source=sha(body+'\n'+q),template=template,publisher=src,split=split))
    return rows
def manifest(rows):
    return [{k:r[k] for k in ('id','source','template','publisher','split')} for r in rows]
def candidates(r):
    nums=r['nums']; out=[]
    for op in OPS_LIST:
        for i,a in enumerate(nums):
            for j,b in enumerate(nums):
                if i==j or op in ('add','mul') and i>j or op=='div' and b==0:continue
                v=calc(op,a,b)
                if v>=0 and int(v)==v:out.append((op,i,j))
    return sorted(out)
def terms(text,ns):
    ts=TOK.findall(text.lower())
    return ['#' if t.isdigit() else t for t in ts]
def global_features(r):
    f={}
    for prefix, txt in [('b',r['body']),('q',r['question'])]:
        ts=terms(txt,r['nums'])
        for t in ts:f[prefix+':'+t]=1.
        for a,b in zip(ts,ts[1:]):f[prefix+':'+a+' '+b]=1.
    return f
def feature(r,c,g):
    op,i,j=c; ns=r['nums']; a,b=ns[i],ns[j]
    f={op+'|'+k:v for k,v in g.items()}
    for k in (op,f'{op}:i={i}',f'{op}:j={j}',f'{op}:d={j-i}',f'{op}:n={len(ns)}',f'{op}:greater={a>b}',f'{op}:one={a==1 or b==1}',f'{op}:integerdiv={b!=0 and a%b==0}'):f[k]=1.
    tokens=TOK.findall((r['body']+' '+r['question']).lower()); q=set(terms(r['question'],ns))
    for role,val in [('a',a),('b',b)]:
        pos=next(k for k,t in enumerate(tokens) if t.isdigit() and int(t)==val)
        local=tokens[max(0,pos-4):pos]+tokens[pos+1:pos+5]
        if q.intersection(t for t in local if not t.isdigit()):f[f'{op}:{role}:overlap']=1.
        for offset in range(-4,5):
            if offset and 0<=pos+offset<len(tokens):
                t=tokens[pos+offset];t='#' if t.isdigit() else t
                f[f'{op}:{role}:{offset}:{t}']=1.
    return f
def normalized(p,r,order):
    if p=='hold':return None
    op,x,y=p.split(); ix=order[ord(x)-65]; iy=order[ord(y)-65]
    if op in ('add','mul'):ix,iy=sorted((ix,iy))
    return (op,ix,iy)
def inventory_complete(nums,inventory):
    return len(set(inventory))==len(inventory) and set(nums)==set(inventory)
def encode(c,order):
    if c is None:return 'hold'
    op,i,j=c
    return f'{op} {chr(65+order.index(i))} {chr(65+order.index(j))}'
def rank(cs,scores):
    return [c for _,c in sorted(zip(scores,cs),key=lambda z:(-z[0],z[1]))]
def softmax(a):
    a=np.asarray(a);e=np.exp(a-a.max());return e/e.sum()
def fit_model(x,y,c):
    return LogisticRegression(C=c,solver='liblinear',random_state=507,max_iter=500).fit(x,y)
def process(file,repeat=False):
    start=time.process_time();rows=cohort(file); source_cpu=time.process_time()-start
    assert manifest(rows)==json.loads((OUT/'source-manifest.json').read_text())
    counts=Counter(r['split'] for r in rows);assert all(counts[k]>=v for k,v in dict(test=150,fit=200,tune=30,cal=50).items())
    parts={s:[r for r in rows if r['split']==s] for s in counts}
    hasher=FeatureHasher(n_features=4096,input_type='dict')
    # Train and tune separately; no heldout features or labels enter fit.
    def build_features(rs,full):
        if not full:return hasher.transform([global_features(r) for r in rs])
        return hasher.transform([feature(r,c,g) for r in rs for g in [global_features(r)] for c in candidates(r)])
    def labels(rs):return np.array([int(c==r['gold']) for r in rs for c in candidates(r)])
    def groups(rs,scores):
        n=0
        for r in rs:
            cs=candidates(r);a=scores[n:n+len(cs)];n+=len(cs);yield r,cs,a
        assert n==len(scores)
    times={};t=time.process_time()
    base=fit_model(build_features(parts['fit'],False),[r['gold'][0] for r in parts['fit']],1)
    times['base_fit']=time.process_time()-t
    t=time.process_time();xf=build_features(parts['fit'],True);yf=labels(parts['fit']);xt=build_features(parts['tune'],True);tune=[]
    for c in (.1,1.,10.):
        m=fit_model(xf,yf,c);n=sum(rank(cs,a)[0]==r['gold'] for r,cs,a in groups(parts['tune'],m.decision_function(xt)));tune.append((n,-c,m))
    best=max(tune,key=lambda p:p[:2]);model=best[2];times['full_fit_tune']=time.process_time()-t
    t=time.process_time();cal=[]
    for r,cs,a in groups(parts['cal'],model.decision_function(build_features(parts['cal'],True))):
        cal.append(float(1-softmax(a)[cs.index(r['gold'])]))
    k=math.ceil((len(cal)+1)*.9);threshold=sorted(cal)[k-1] if k<=len(cal) else 1.;times['cal']=time.process_time()-t
    test=parts['test'];t=time.process_time();bs=base.predict_proba(build_features(test,False));boutputs=[]
    for r,ps in zip(test,bs):
        scores=dict(zip(base.classes_,ps))
        c=min(candidates(r),key=lambda c:(-scores.get(c[0],0),c[1],c[2],c[0]));boutputs.append(c)
    times['base_inference']=time.process_time()-t
    t=time.process_time();foutputs=[]
    for r,cs,a in groups(test,model.decision_function(build_features(test,True))):
        ranked=rank(cs,a);ps=dict(zip(cs,softmax(a)));selected=[c for c in ranked if 1-ps[c]<=threshold];foutputs.append((ranked,selected))
    times['full_inference']=time.process_time()-t
    t=time.process_time();lex=[]
    for r in test:
        order=list(range(len(r['nums'])));v=dict(r=r,inv=dict(zip('ABCDE',r['nums'])))
        lex.append(normalized(lexical(v),r,order))
    times['lexical_inference']=time.process_time()-t
    receipts=[];metrics={};diff=[]
    for r,l,b,(ranked,selected) in zip(test,lex,boutputs,foutputs):
        gold=r['gold'];n=len(r['nums']);order=list(range(n));reverse=order[::-1]
        o=dict(id=r['id'],source=r['source'],publisher=r['publisher'],n=n,arms={},top3=[list(c) for c in ranked[:3]],set=[list(c) for c in selected],missing_hold=not inventory_complete(r['nums'],[v for i,v in enumerate(r['nums']) if i!=gold[1]]) if n>2 else None)
        for name,c in [('lexical',l),('base',b),('full',ranked[0])]:
            value=None
            if c in candidates(r):
                op,i,j=c;value=int(calc(op,r['nums'][i],r['nums'][j]))
            o['arms'][name]=dict(forward=encode(c,order),reverse=encode(c,reverse),value=value,exact=c==gold and value is not None)
        o['singleton_correct']=len(selected)==1 and selected[0]==gold
        o['singleton_wrong']=len(selected)==1 and selected[0]!=gold
        o['choice_correct']=2<=len(selected)<=3 and gold in selected
        o['top3_correct']=gold in ranked[:3]
        diff.append(int(ranked[0]==gold)-int(b==gold));receipts.append(o)
    times['common_receipts']=time.process_time()-t
    for name in ('lexical','base','full'):
        correct=sum(r['arms'][name]['exact'] for r in receipts)
        metrics[name]=dict(correct=correct,numeric_correct=sum(row['arms'][name]['value']==r['y'] for row,r in zip(receipts,test)),wrong_executable=sum(row['arms'][name]['value'] is not None and not row['arms'][name]['exact'] for row in receipts),cpu_per_correct=times[name+'_inference']/correct if correct else None)
    rng=np.random.default_rng(507);boot=np.asarray(diff)[rng.integers(0,len(diff),(2000,len(diff)))].mean(axis=1)
    metrics.update(n=len(test),counts=dict(counts),tune=[dict(C=-c,correct=n) for n,c,_ in tune],selected_C=-best[1],cal_threshold=threshold,delta=float(np.mean(diff)),ci=list(map(float,np.percentile(boot,[2.5,97.5]))),singleton_correct=sum(r['singleton_correct'] for r in receipts),singleton_wrong=sum(r['singleton_wrong'] for r in receipts),choice_correct=sum(r['choice_correct'] for r in receipts),top3_correct=sum(r['top3_correct'] for r in receipts),set_coverage=sum(r['singleton_correct'] or r['choice_correct'] for r in receipts),missing_controls=sum(r['missing_hold'] is not None for r in receipts),missing_holds=sum(r['missing_hold'] is True for r in receipts),set_sizes=dict(Counter(len(r['set']) for r in receipts)),times=times,source_cpu=source_cpu,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,fitted_bytes=int(model.coef_.nbytes+model.intercept_.nbytes),total_cpu=time.process_time()-start)
    for key in ['publisher','n']:
        strata={}
        for value in sorted({row[key] for row in receipts}):
            sub=[r for r in receipts if r[key]==value]
            strata[str(value)]={'n':len(sub),**{a:sum(r['arms'][a]['exact'] for r in sub) for a in ('lexical','base','full')},'singleton_wrong':sum(r['singleton_wrong'] for r in sub),'choice_correct':sum(r['choice_correct'] for r in sub)}
        metrics[key+'_strata']=strata
    if repeat:
        assert receipts==[json.loads(s) for s in (OUT/'receipts.jsonl').read_text().splitlines()]
        print('deterministic receipts:',len(receipts));return
    (OUT/'receipts.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in receipts))
    (OUT/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n');print(json.dumps(metrics,indent=2))
if __name__=='__main__':
    file=Path(sys.argv[2])
    if sys.argv[1]=='prepare':
        rows=cohort(file);(OUT/'source-manifest.json').write_text(json.dumps(manifest(rows),indent=2)+'\n');print(Counter(r['split'] for r in rows))
    else:process(file,sys.argv[1]=='repeat')
