"""X130 fixed older venues -> contemporary venue replay on published normalized scores."""
import argparse,csv,hashlib,itertools,json,math,resource,time
from collections import Counter,defaultdict
from pathlib import Path
PINS={
'iclr2021':('90d114eedcf2cf65c339647e0f585b4298f6d4a2d76e0c20fe2309b25bd70f5a','5f390010547effd2d5bd365dca55a158391137245ae142a9238812be776103bf'),
'iclr2022':('c94497563d6922363d704b18fea53e7d8a64f1b091381f612c56e4e75b34521e','404f9eeee78648e607338524a7113c42422724956e2c0ff00f30c0c31d4172d7'),
'neurips2022':('a9d341f49c0ed32c3cfafecf5628b0272de561dfd040cdef26d5142cd6fa9bfd','ea20b33e41d68b36bbd6437a7b75dc2d0113f60eea68e302876325740bb17b6e'),
'2023-25':('445d04dd649dac0c19acd832e8146b4891185cdc49fc25e286812390d3c35fc3','762888b192946663c95fd6ced27e5817c25331f2f8f1fc1edf9cf02dada274fd')}
MODELS=('deepseek-v4-flash-0731','gemini-3.1-pro','glm-5.2','gpt-5.6-terra')
GRID=[i/20 for i in range(1,20)]
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def source(path):
    groups={'cal':[],'test':[]};lineage=defaultdict(Counter);allkeys=defaultdict(set)
    for name,(csvpin,mpin) in PINS.items():
        table=(path/(name+'.csv')).read_bytes();manifest=(path/(name+'.json')).read_bytes()
        assert hashlib.sha256(table).hexdigest()==csvpin and hashlib.sha256(manifest).hexdigest()==mpin
        cohort='test' if name=='2023-25' else 'cal'
        logs=defaultdict(list)
        for row in csv.DictReader(table.decode().splitlines()):
            if row['call_type']=='review' and row['run_idx']=='0' and row['model_id'] in MODELS:logs[(row['venue_key'],row['paper_id'],row['model_id'])].append(row)
        for m in json.loads(manifest)['papers']:
            venue,pid=m['venue_key'],m['paper_id'];c=lineage[venue];c['manifest']+=1;allkeys[pid].add(cohort)
            if m['outcome'] not in ('accept','reject'):c['withdraw']+=1;continue
            rowsets=[logs[venue,pid,model] for model in MODELS]
            if not all(rowsets):c['missing']+=1;continue
            if any(any(x!=rs[0] for x in rs) for rs in rowsets):c['conflicting_duplicate']+=1;continue
            c['coalesced_duplicate']+=sum(len(rs)-1 for rs in rowsets)
            try:
                score=[float(rs[0]['score']) for rs in rowsets];human=float(m['normalized_score']);hr=[float(rs[0]['human_normalized']) for rs in rowsets]
            except (ValueError,TypeError):c['invalid_score']+=1;continue
            if not all(math.isfinite(v) and 0<=v<=1 for v in score+[human]+hr):c['invalid_score']+=1;continue
            if any(rs[0]['outcome']!=m['outcome'] for rs in rowsets) or any(abs(v-human)>1e-6 for v in hr):c['manifest_mismatch']+=1;continue
            groups[cohort].append({'venue':venue,'pid':pid,'id':h(venue+':'+pid),'y':int(m['outcome']=='accept'),'human':human,'scores':score})
    for k,rows in groups.items():
        keep=[]
        for r in rows:
            c=lineage[r['venue']]
            if len(allkeys[r['pid']])>1:c['cross_split_overlap']+=1;continue
            keep.append(r);c['included']+=1
        groups[k]=sorted(keep,key=lambda r:(r['venue'],r['id']))
    return groups,{k:dict(v) for k,v in lineage.items()}
def mean(xs):return sum(xs)/len(xs)
def pearson(xs,ys):
    a,b=mean(xs),mean(ys);xx=sum((x-a)**2 for x in xs);yy=sum((y-b)**2 for y in ys)
    return sum((x-a)*(y-b) for x,y in zip(xs,ys))/math.sqrt(xx*yy) if xx*yy else None
def metric(rows,preds):
    strata={}
    for v in sorted({r['venue'] for r in rows})+['pooled']:
        ix=[i for i,r in enumerate(rows) if v=='pooled' or r['venue']==v]
        conf=[[sum(rows[i]['y']==y and preds[i]==p for i in ix) for p in (0,1)] for y in (0,1)]
        n=len(ix);assert all(sum(c)>0 for c in conf)
        strata[v]={'n':n,'confusion':conf,'accuracy':(conf[0][0]+conf[1][1])/n,'balanced':mean([conf[j][j]/sum(conf[j]) for j in (0,1)])}
    strata['macro_balanced']=mean([x['balanced'] for k,x in strata.items() if k!='pooled'])
    return strata
def score(r,pair):return mean([r['scores'][i] for i in pair])
def pred(rows,pair,t):return [int(score(r,pair)>=t) for r in rows]
def thresholds(cal,sets):
    out={}
    for pair in sets:
        scored=[]
        for t in GRID:
            m=metric(cal,pred(cal,pair,t));scored.append((m['macro_balanced'],m['pooled']['accuracy'],-abs(t-.5),-t))
        star=max(scored);out[pair]={'threshold':-star[3],'macro_balanced':star[0],'accuracy':star[1]}
    return out
def combkey(p):return '+'.join(MODELS[i] for i in p)
def bin_(d):return sum(d>=x for x in (.05,.15,.30))
def policy_value(cal,first,pair,threshold):
    t=threshold[first]['threshold'];pm=pred(cal,first,t);pp=pred(cal,pair,threshold[pair]['threshold'])
    cells=defaultdict(list)
    for r,a,b in zip(cal,pm,pp):
        gain=int(b==r['y'])-int(a==r['y']);d=bin_(abs(score(r,first)-t))
        for k in [(a,d),(a,None),(None,None)]:cells[k].append(gain)
    value={}
    for a in (0,1):
        for d in range(4):
            z=cells[a,d];z=z if len(z)>=20 else cells[a,None] or cells[None,None]
            value[f'{a}:{d}']=mean(z)
    return value
def audit_agreement(rows,scores,a,b):
    results={}
    for v in sorted({r['venue'] for r in rows})+['pooled']:
        idx=[i for i,r in enumerate(rows) if r['venue']==v or v=='pooled']
        agree=[i for i in idx if a[i]==b[i]]
        ea=[int(a[i]!=rows[i]['y']) for i in idx];eb=[int(b[i]!=rows[i]['y']) for i in idx]
        results[v]={'n':len(idx),'agree':len(agree),'agree_correct':sum(a[i]==rows[i]['y'] for i in agree),'coverage':len(agree)/len(idx),'agree_accuracy':sum(a[i]==rows[i]['y'] for i in agree)/len(agree) if agree else None,'both_wrong':sum(x*y for x,y in zip(ea,eb))/len(idx),'independent_product':mean(ea)*mean(eb),'phi':pearson(ea,eb)}
    return results
def continuous(rows,pair):
    return {v:{'pearson':pearson([score(r,pair) for r in rr],[r['human'] for r in rr]),'mae':mean([abs(score(r,pair)-r['human']) for r in rr])} for v in sorted({r['venue'] for r in rows})+['pooled'] for rr in [[r for r in rows if r['venue']==v or v=='pooled']]}
def main(data,out):
    start=time.perf_counter();groups,lineage=source(data);cal,test=groups['cal'],groups['test'];sets=[(i,) for i in range(4)]+list(itertools.combinations(range(4),2))
    th=thresholds(cal,sets)
    order=lambda p:(-th[p]['macro_balanced'],-th[p]['accuracy'],combkey(p))
    single=sorted(sets[:4],key=order);first=single[0];strong=tuple(sorted(first+single[1]));pairs=[p for p in sets[4:] if first[0] in p];pair=min(pairs,key=order)
    second=tuple(i for i in pair if i not in first);pv=policy_value(cal,first,pair,th)
    outmetrics={};allpred={}
    for p in sets:
        y=pred(test,p,th[p]['threshold']);allpred[combkey(p)]=y;outmetrics[combkey(p)]={'classification':metric(test,y),'continuous':continuous(test,p)}
    primary=allpred[combkey(first)];secondary=allpred[combkey(second)];both=allpred[combkey(pair)]
    choices={}
    for policy in ['margin','value']+[f'hash-{i}' for i in range(8)]:
        selected=set()
        for v in sorted({r['venue'] for r in test}):
            indexes=[i for i,r in enumerate(test) if r['venue']==v];t=th[first]['threshold']
            def key(i):
                r=test[i];d=abs(score(r,first)-t);seed=int(policy.split('-')[1]) if policy.startswith('hash-') else 0
                tie=h(f"{seed}:{v}:{r['pid']}")
                return (d,tie) if policy=='margin' else (-pv[f'{primary[i]}:{bin_(d)}'],tie) if policy=='value' else (0,tie)
            selected.update(sorted(indexes,key=key)[:len(indexes)//2])
        y=[both[i] if i in selected else primary[i] for i in range(len(test))]
        choices[policy]={'selected':[test[i]['id'] for i in sorted(selected)],'predictions':y,'metrics':metric(test,y),'calls':len(test)+len(selected)}
    res={'lineage':lineage,'test_ids':[r['id'] for r in test],'test_labels':[r['y'] for r in test],'cal_ids':[r['id'] for r in cal],'thresholds':{combkey(p):v for p,v in th.items()},'first':combkey(first),'strong_pair':combkey(strong),'pair':combkey(pair),'second':combkey(second),'utility':pv,'individual_pair':outmetrics,'preds':allpred,'agreement':audit_agreement(test,None,primary,secondary),'partial':choices}
    out.mkdir(parents=True,exist_ok=True);(out/'receipt.json').write_text(json.dumps(res,sort_keys=True,separators=(',',':'))+'\n')
    (out/'timing.json').write_text(json.dumps({'seconds':time.perf_counter()-start,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})+'\n')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('data',type=Path);a.add_argument('out',type=Path);p=a.parse_args();main(p.data,p.out)
