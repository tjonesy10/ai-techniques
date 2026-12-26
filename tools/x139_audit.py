"""Independent re-count of frozen Bayesian correctness-head outcomes."""
import argparse,copy,hashlib,json,math,pathlib,re,resource,time
import numpy as np
from scipy.special import expit
from tools.x138_audit import select as prior_select
def read(p):return json.loads(p.read_text())
def lines(p):return [json.loads(x) for x in p.read_text().splitlines() if x]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def get_cases(assets,p1,p2):
    summary=read(pathlib.Path('runs/X136-heldout-001/summary.json'));assert digest(p1)==summary['receipt_sha256']
    old={r['id']:r for r in read(p1)['methods']['lexical']['ranked']}
    skip=set(old)|{x['id'] for x in read(p2)['rows']}|{x[0] for x in prior_select(assets,p1,p2)[0]}
    refs={x['id']:x['ground_truth'] for x in lines(assets/'answers.json')}
    population={};fresh=[];counts={}
    for rel,file in [(True,'multiple.json'),(False,'irrelevance.json')]:
        eligible=[]
        for r in lines(assets/file):
            q=r['question'];f=r['function']
            if len(q)!=1 or len(q[0])!=1 or q[0][0].get('role')!='user' or type(q[0][0].get('content')) is not str:continue
            if len(f)<(2 if rel else 1):continue
            if not all(type(t.get('name')) is str and t['name'] and type(t.get('description')) is str and type(t.get('parameters')) is dict for t in f):continue
            names=[t['name'] for t in f]
            if len(set(names))!=len(names):continue
            target=None
            if rel:
                ans=refs.get(r['id'],[])
                if len(ans)!=1 or len(ans[0])!=1:continue
                target=list(ans[0])[0]
                if target not in names:continue
            row=(r['id'],names,target)
            population[r['id']]=row
            if r['id'] not in skip:eligible.append(row)
        eligible.sort(key=lambda x:hashlib.sha256(('X139:'+x[0]).encode()).hexdigest());assert len(eligible)>=128
        counts['relevant' if rel else 'irrelevant']=len(eligible);fresh.extend((r[0],r[1],r[2],'fresh') for r in eligible[:128])
    dev=[(*population[i],r['split']) for i,r in old.items()]
    return dev+fresh,counts
def near(a,b,tol=1e-8):
    assert np.allclose(a,b,rtol=tol,atol=tol)
def get_features(s):
    l=s['lexical'];m=s['mini'];h=s['hybrid'];k=max(range(len(h)),key=h.__getitem__)
    assert len(l)==len(h)==len(m) and all(math.isfinite(x) for a in (l,m,h) for x in a)
    near(h,[(a+b)/2 for a,b in zip(l,m)],1e-12)
    delta=lambda x:sorted(x)[-1]-sorted(x)[-2] if len(x)>1 else 0.
    return k,[math.log(1+len(h)),h[k],delta(h),l[k],delta(l),m[k],delta(m),int(max(range(len(l)),key=l.__getitem__)==k),int(max(range(len(m)),key=m.__getitem__)==k)]
def calc(rows,k,t):
    picked=[r for r in rows if t is not None and r['decision'][k]>=t]
    right=sum(r['correct'] for r in picked);ir=sum(r['target'] is None for r in rows);nr=len(rows)-ir
    return dict(accepted=len(picked),correct_accepted=right,wrong_accepted=len(picked)-right,precision=right/len(picked) if picked else None,irrelevance_rejection=(ir-sum(r['target'] is None for r in picked))/ir if ir else None,coverage=right/nr if nr else None)
def verify_metrics(rows,metrics):
    cal=[r for r in rows if r['split']=='test'];test=[r for r in rows if r['split']=='fresh']
    result={}
    for k in ('raw','map','mean','lower'):
        options=[]
        for score in {r['decision'][k] for r in cal}:
            s=calc(cal,k,score)
            if s['accepted']>=25 and s['precision']>=.9 and s['irrelevance_rejection']>=.9:options.append((s['correct_accepted'],s['precision'],score))
        threshold=sorted(options)[-1][-1] if options else None
        ranked=sorted(enumerate(test),key=lambda pair:(-pair[1]['decision'][k],pair[0]))
        fixed={str(n):dict(correct=sum(x[1]['correct'] for x in ranked[:n]),risk=1-sum(x[1]['correct'] for x in ranked[:n])/n) for n in (32,64,128)}
        novel=[r for r in test if r['novel']]
        actual=dict(threshold=threshold,calibration=calc(cal,k,threshold),test=calc(test,k,threshold),fixed_coverage=fixed,novel=dict(n=len(novel),**calc(novel,k,threshold)))
        if k in ('map','mean'):
            probs=[min(1-1e-12,max(1e-12,r['decision'][k])) for r in test]
            actual['brier']=sum((p-r['correct'])**2 for p,r in zip(probs,test))/len(test)
            actual['nll']=sum(-math.log(p if r['correct'] else 1-p) for p,r in zip(probs,test))/len(test)
            near(actual['brier'],metrics[k]['brier']);near(actual['nll'],metrics[k]['nll'])
        for a in ('threshold','calibration','test','fixed_coverage','novel'):
            actual_v=actual[a];wanted=metrics[k][a]
            if isinstance(actual_v,dict) and 'irrelevance_rejection' in actual_v:
                for key,val in actual_v.items():
                    if isinstance(val,float):near(val,wanted[key],1e-12)
                    else:assert val==wanted[key]
            else:assert actual_v==wanted
        result[k]=actual
    gates={'nll':result['mean']['nll']<=.98*result['map']['nll']}
    for k in ('mean','lower'):
        s=result[k]['test'];gates[k+'_acceptance']=s['accepted']>=25 and s['precision']>=.9 and s['irrelevance_rejection']>=.9 and s['correct_accepted']>=result['map']['test']['correct_accepted']+10
    return gates
def audit(cases,counts,old_scores,r):
    assert len(cases)==len(r['rows']) and counts==r['eligible']
    train_names={n for _,names,_,split in cases if split=='calibration' for n in names}
    assert len(train_names)==r['train_names']
    assert len({n for _,names,_,split in cases if split=='fresh' for n in names})==r['fresh_names']
    x=[];labels=[];train=[]
    for i,((id,names,target,split),row) in enumerate(zip(cases,r['rows'])):
        assert (id,target,split)==(row['id'],row['target'],row['split'])
        if split!='fresh':assert old_scores[id]['names']==names and old_scores[id]['scores']==row['scores']
        k,f=get_features(row['scores']);assert len(row['scores']['hybrid'])==len(names);near(f,row['features'],1e-12)
        assert row['top']==names[k] and row['correct']==(target==names[k]) and row['novel']==(not set(names)&train_names)
        x.append(f);labels.append(row['correct']);train.append(split=='calibration')
    x=np.asarray(x);train=np.asarray(train);labels=np.asarray(labels);mu=x[train].mean(axis=0);sd=x[train].std(axis=0);sd[sd==0]=1
    near(mu,r['mean']);near(sd,r['std'])
    z=np.column_stack([np.ones(len(x)),(x-mu)/sd]);b=np.array(r['beta']);h=np.eye(len(b));grad=b.copy()
    for v,y in zip(z[train],labels[train]):
        p=float(expit(np.dot(v,b)));grad+=(p-y)*v;h+=p*(1-p)*np.outer(v,v)
    assert max(abs(grad))<0.0001,grad
    cov=np.array(r['cov']);near(h@cov,np.eye(len(b)),1e-8);assert np.all(np.linalg.eigvalsh(cov)>0)
    nodes,weights=np.polynomial.hermite.hermgauss(20)
    for v,row in zip(z,r['rows']):
        m=float(np.dot(v,b));var=float(v@cov@v);near(var,row['variance'])
        pred=sum(w*float(expit(m+math.sqrt(2*var)*n)) for n,w in zip(nodes,weights))/math.sqrt(math.pi)
        for k,p in [('raw',row['features'][1]),('map',float(expit(m))),('lower',float(expit(m-1.6448536269514722*math.sqrt(var)))),('mean',pred)]:near(p,row['decision'][k],1e-8)
    gates=verify_metrics(r['rows'],r['metrics']);assert gates==r['gates']
    return gates
def main(assets,p1,p2,old_scores_path,out):
    t=time.perf_counter()
    assert digest(old_scores_path)==read(pathlib.Path('runs/X136-heldout-001/summary.json'))['scores_sha256']
    cs,counts=get_cases(assets,p1,p2);dev={x['id']:x for x in read(old_scores_path)}
    r=read(out/'receipt.json');g=audit(cs,counts,dev,r);controls={}
    for name in ('target','feature','posterior','threshold','score','aggregate'):
        c=copy.deepcopy(r)
        if name=='target':c['rows'][0]['target']='not-valid'
        elif name=='feature':c['rows'][0]['features'][0]+=1
        elif name=='posterior':c['cov'][0][0]+=1
        elif name=='threshold':c['metrics']['mean']['threshold']=999
        elif name=='score':c['rows'][0]['decision']['mean']+=.2
        else:c['metrics']['map']['test']['accepted']+=1
        try:audit(cs,counts,dev,c);controls[name]=False
        except AssertionError:controls[name]=True
    assert all(controls.values())
    result=dict(cases=len(cs),gates=g,controls=controls,timing=dict(wall_s=time.perf_counter()-t,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('assets','p1','p2','old_scores','out'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();main(a.assets,a.p1,a.p2,a.old_scores,a.out)
