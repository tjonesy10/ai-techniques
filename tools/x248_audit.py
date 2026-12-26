"""Independent source census, probability replay, and decision verification."""
import argparse,copy,hashlib,json,math,re
from pathlib import Path
import joblib
import numpy as np
from scipy.special import expit

def inspect(source,outdir,record):
    rows=json.loads(source.read_bytes());part=[[],[],[]];groups={}
    for i,x in enumerate(rows):
        key=' '.join(x['question'].casefold().split())
        v=int.from_bytes(hashlib.sha256(('X248:'+key).encode()).digest()[:4],'big')%100
        k=0 if v<60 else 1 if v<80 else 2
        if key in groups and groups[key]!=k:raise ValueError('overlap')
        groups[key]=k;part[k].append(i)
    for s,ids in zip(('fit','cal','trial'),part):
        expected={'rows':len(ids),'ambiguous':sum(rows[i]['is_ambiguous'] for i in ids)}
        if record['counts'][s]!=expected:raise ValueError('census')
    fit=part[0];maj=sum(rows[i]['is_ambiguous'] for i in fit)>=len(fit)/2
    thresholds={};scores={}
    for name in ('word','word_char'):
        model=joblib.load(outdir/(name+'.joblib'));vec,clf=model.steps[0][1],model.steps[1][1]
        scores[name]={}
        for s,ids in zip(('cal','trial'),part[1:]):
            matrix=vec.transform([rows[i]['question'] for i in ids])
            p=np.round(expit((matrix@clf.coef_.T).ravel()+clf.intercept_[0]),12)
            scores[name][s]=p.tolist()
        best=(0,None)
        for t in [x/100 for x in range(50,100,5)]+[.99]:
            accepted=[i for i,p in zip(part[1],scores[name]['cal']) if round(1-p,12)>=t]
            good=sum(not rows[i]['is_ambiguous'] for i in accepted)
            if len(accepted)>=30 and 100*good>=95*len(accepted) and len(accepted)>=best[0]:best=(len(accepted),t)
        thresholds[name]=best[1]
    if thresholds!=record['thresholds']:raise ValueError('thresholds')
    total=0
    for s,ids in zip(('cal','trial'),part[1:]):
        rec=record['receipts'][s]
        if len(rec)!=len(ids):raise ValueError('receipt length')
        for j,(i,r) in enumerate(zip(ids,rec)):
            x=rows[i]
            if r['index']!=i or r['label']!=x['is_ambiguous']:raise ValueError('source label')
            words=re.findall(r'\b\w+\b',x['question'])
            year=any(len(w)==4 and w.isascii() and w.isdigit() and 1000<=int(w)<=2099 for w in words)
            holds={'majority':maj,'year':not year}
            for name in scores:
                p=scores[name][s][j]
                if abs(p-r['scores'][name])>1e-11:raise ValueError('probability')
                holds[name]=p>=.5
                t=thresholds[name];holds[name+'_cal']=t is None or round(1-p,12)<t
            if holds!=r['holds']:raise ValueError('policy')
            total+=len(holds)
    return total,len(groups)

def run(source,outdir):
    r=json.loads((outdir/'receipts.json').read_text());n,g=inspect(source,outdir,r)
    changes=[lambda a:a['counts']['cal'].__setitem__('rows',-1),
             lambda a:a['thresholds'].__setitem__('word',.01),
             lambda a:a['receipts']['trial'].pop(),
             lambda a:a['receipts']['trial'][0].__setitem__('index',-1),
             lambda a:a['receipts']['trial'][0]['scores'].__setitem__('word',-0.5),
             lambda a:a['receipts']['trial'][0]['holds'].__setitem__('year',not a['receipts']['trial'][0]['holds']['year'])]
    rejected=0
    for change in changes:
        bad=copy.deepcopy(r);change(bad)
        try:inspect(source,outdir,bad)
        except ValueError:rejected+=1
        else:raise ValueError('corrupt receipt accepted')
    return {'policy_decisions_checked':n,'groups':g,'controls_rejected':rejected}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('outdir',type=Path);a=p.parse_args();print(json.dumps(run(a.source,a.outdir),indent=2))
