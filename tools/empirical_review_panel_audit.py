"""Independent SQLite provenance join and NumPy policy verification."""
import argparse,copy,csv,hashlib,json,itertools,math,resource,sqlite3,time
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
# Literal pins from registered protocol; no candidate imports.
PINS=[
('iclr2021','90d114eedcf2cf65c339647e0f585b4298f6d4a2d76e0c20fe2309b25bd70f5a','5f390010547effd2d5bd365dca55a158391137245ae142a9238812be776103bf'),
('iclr2022','c94497563d6922363d704b18fea53e7d8a64f1b091381f612c56e4e75b34521e','404f9eeee78648e607338524a7113c42422724956e2c0ff00f30c0c31d4172d7'),
('neurips2022','a9d341f49c0ed32c3cfafecf5628b0272de561dfd040cdef26d5142cd6fa9bfd','ea20b33e41d68b36bbd6437a7b75dc2d0113f60eea68e302876325740bb17b6e'),
('2023-25','445d04dd649dac0c19acd832e8146b4891185cdc49fc25e286812390d3c35fc3','762888b192946663c95fd6ced27e5817c25331f2f8f1fc1edf9cf02dada274fd')]
MODELS=['deepseek-v4-flash-0731','gemini-3.1-pro','glm-5.2','gpt-5.6-terra']
def sha(s):return hashlib.sha256(s.encode('utf8')).hexdigest()
def read(path,pin):
    raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==pin;return raw
def source(path):
    db=sqlite3.connect(':memory:')
    db.executescript('CREATE TABLE manifest(cohort TEXT,venue TEXT,pid TEXT,outcome TEXT,human REAL,PRIMARY KEY(venue,pid));CREATE TABLE score(venue TEXT,pid TEXT,model TEXT,outcome TEXT,human TEXT,score TEXT,payload TEXT);')
    for name,c,m in PINS:
        for row in json.loads(read(path/(name+'.json'),m))['papers']:
            db.execute('INSERT INTO manifest VALUES(?,?,?,?,?)',('test' if name=='2023-25' else 'cal',row['venue_key'],row['paper_id'],row['outcome'],row['normalized_score']))
        values=[]
        for row in csv.DictReader(read(path/(name+'.csv'),c).decode().splitlines()):
            if row['model_id'] in MODELS and row['run_idx']=='0' and row['call_type']=='review':
                values.append((row['venue_key'],row['paper_id'],row['model_id'],row['outcome'],row['human_normalized'],row['score'],json.dumps(row,sort_keys=True)))
        db.executemany('INSERT INTO score VALUES(?,?,?,?,?,?,?)',values)
    db.execute('CREATE INDEX idx ON score(venue,pid,model)')
    overlap={p for p, in db.execute('SELECT pid FROM manifest GROUP BY pid HAVING COUNT(DISTINCT cohort)>1')}
    groups=defaultdict(list);counts=defaultdict(Counter)
    for cohort,v,pid,outcome,hr in db.execute('SELECT * FROM manifest'):
        cnt=counts[v];cnt['manifest']+=1
        if outcome not in ('accept','reject'):cnt['withdraw']+=1;continue
        z=db.execute('SELECT model,COUNT(*),COUNT(DISTINCT payload),MIN(outcome),MIN(human),MIN(score) FROM score WHERE venue=? AND pid=? GROUP BY model ORDER BY model',(v,pid)).fetchall()
        if [r[0] for r in z]!=MODELS:cnt['missing']+=1;continue
        if any(r[2]!=1 for r in z):cnt['conflicting_duplicate']+=1;continue
        cnt['coalesced_duplicate']+=sum(r[1]-1 for r in z)
        try:human=float(hr);hr2=[float(r[4]) for r in z];scores=[float(r[5]) for r in z]
        except (ValueError,TypeError):cnt['invalid_score']+=1;continue
        if any(not math.isfinite(q) or q<0 or q>1 for q in [human,*hr2,*scores]):cnt['invalid_score']+=1;continue
        if any(r[3]!=outcome for r in z) or any(abs(q-human)>1e-6 for q in hr2):cnt['manifest_mismatch']+=1;continue
        if pid in overlap:cnt['cross_split_overlap']+=1;continue
        cnt['included']+=1;groups[cohort].append((v,pid,sha(v+':'+pid),int(outcome=='accept'),human,scores))
    return {k:sorted(v,key=lambda r:(r[0],r[2])) for k,v in groups.items()},{k:dict(v) for k,v in counts.items()}
def close(a,b):
    if isinstance(a,dict):
        assert a.keys()==b.keys()
        for k in a:close(a[k],b[k])
    elif isinstance(a,(list,tuple)):
        assert len(a)==len(b)
        for x,y in zip(a,b):close(x,y)
    elif isinstance(a,float):assert b is not None and math.isclose(a,b,abs_tol=1e-10,rel_tol=1e-10),(a,b)
    else:assert a==b,(a,b)
class Split:
    def __init__(self,records):
        self.r=records;self.v=np.asarray([r[0] for r in records]);self.y=np.asarray([r[3] for r in records]);self.h=np.asarray([r[4] for r in records]);self.s=np.asarray([r[5] for r in records])
        self.masks={v:self.v==v for v in sorted(set(self.v))};self.masks['pooled']=np.ones(len(self.y),dtype=bool)
    def values(self,ids):return self.s[:,ids].mean(axis=1)
    def stats(self,pred):
        out={}
        for v,m in self.masks.items():
            y,p=self.y[m],pred[m];c=np.bincount(2*y+p,minlength=4).reshape(2,2);n=int(c.sum())
            out[v]={'n':n,'confusion':c.tolist(),'accuracy':int(c.trace())/n,'balanced':(int(c[0,0])/int(c[0].sum())+int(c[1,1])/int(c[1].sum()))/2}
        out['macro_balanced']=sum(x['balanced'] for k,x in out.items() if k!='pooled')/(len(out)-1)
        return out
def corr(x,y):
    return float(np.corrcoef(x,y)[0,1]) if np.std(x)>0 and np.std(y)>0 else None
def names(ids):return '+'.join(MODELS[i] for i in ids)
def train(cal,pairs):
    result={}
    for p in pairs:
        scores=cal.values(p)
        rows=[]
        for t in [i/20 for i in range(1,20)]:
            m=cal.stats((scores>=t).astype(int));rows.append({'threshold':t,'macro_balanced':m['macro_balanced'],'accuracy':m['pooled']['accuracy']})
        result[p]=sorted(rows,key=lambda m:(-m['macro_balanced'],-m['accuracy'],abs(m['threshold']-.5),m['threshold']))[0]
    return result
def inspect(record,bank,lin):
    close(lin,record['lineage'])
    C=Split(bank['cal']);T=Split(bank['test']);close([r[2] for r in C.r],record['cal_ids']);close([r[2] for r in T.r],record['test_ids']);close(T.y.tolist(),record['test_labels'])
    assert set(record['cal_ids']).isdisjoint(record['test_ids'])
    pairs=[(i,) for i in range(4)]+list(itertools.combinations(range(4),2));th=train(C,pairs);close({names(k):v for k,v in th.items()},record['thresholds'])
    order=lambda p:(-th[p]['macro_balanced'],-th[p]['accuracy'],names(p))
    singles=sorted(pairs[:4],key=order);p=singles[0];strong=tuple(sorted(p+singles[1]));pair=sorted([q for q in pairs[4:] if p[0] in q],key=order)[0];second=tuple(i for i in pair if i not in p)
    close([names(p),names(strong),names(pair),names(second)],[record[k] for k in ('first','strong_pair','pair','second')])
    allp={};metrics={}
    for ids in pairs:
        a=T.values(ids);pred=(a>=th[ids]['threshold']).astype(int);allp[ids]=pred;close(pred.tolist(),record['preds'][names(ids)])
        m=T.stats(pred);cont={v:{'pearson':corr(a[z],T.h[z]),'mae':float(np.mean(np.abs(a[z]-T.h[z])))} for v,z in T.masks.items()}
        metrics[names(ids)]={'classification':m,'continuous':cont};close(metrics[names(ids)],record['individual_pair'][names(ids)])
    a,b=allp[p],allp[second];agree={}
    for v,m in T.masks.items():
        y=T.y[m];x=a[m];z=b[m];same=x==z;ea=x!=y;eb=z!=y;n=len(y);ng=int(same.sum());good=int((same&(x==y)).sum())
        agree[v]={'n':n,'agree':ng,'agree_correct':good,'coverage':ng/n,'agree_accuracy':good/ng if ng else None,'both_wrong':float((ea&eb).mean()),'independent_product':float(ea.mean()*eb.mean()),'phi':corr(ea.astype(float),eb.astype(float))}
    close(agree,record['agreement'])
    cscore=C.values(p);cp=(cscore>=th[p]['threshold']).astype(int);cq=(C.values(pair)>=th[pair]['threshold']).astype(int);delta=(cq==C.y).astype(int)-(cp==C.y).astype(int)
    cb=np.digitize(np.abs(cscore-th[p]['threshold']),[.05,.15,.30]);utility={}
    for pred in (0,1):
        for j in range(4):
            z=(cp==pred)&(cb==j)
            if z.sum()<20:z=cp==pred
            if not z.any():z=np.ones(len(cp),dtype=bool)
            utility[f'{pred}:{j}']=float(delta[z].mean())
    close(utility,record['utility'])
    partial={};ts=T.values(p);margins=np.abs(ts-th[p]['threshold']);bins=np.digitize(margins,[.05,.15,.30])
    for k in ['margin','value']+[f'hash-{i}' for i in range(8)]:
        select=np.zeros(len(T.y),dtype=bool)
        for v,mask in T.masks.items():
            if v=='pooled':continue
            ix=np.flatnonzero(mask);seed=int(k.split('-')[1]) if k.startswith('hash') else 0
            def key(i):
                tie=sha(f'{seed}:{v}:{T.r[i][1]}')
                return (float(margins[i]),tie) if k=='margin' else (-utility[f'{a[i]}:{bins[i]}'],tie) if k=='value' else (0,tie)
            select[sorted(ix.tolist(),key=key)[:len(ix)//2]]=True
        y=np.where(select,allp[pair],a);m=T.stats(y);ids=[r[2] for i,r in enumerate(T.r) if select[i]]
        close({'selected':ids,'predictions':y.tolist(),'metrics':m,'calls':len(T.y)+int(select.sum())},record['partial'][k])
        partial[k]={'metrics':m,'calls':len(T.y)+int(select.sum())}
    return {'primary':names(p),'strong_pair':names(strong),'pair':names(pair),'second':names(second),'thresholds':record['thresholds'],'utility':utility,'individual_pair':metrics,'agreement':agree,'partial':partial,'cal_n':len(C.y),'test_n':len(T.y)}
def audit(data,out,repeat):
    start=time.perf_counter();bank,lin=source(data);blob=(out/'receipt.json').read_bytes();assert blob==(repeat/'receipt.json').read_bytes();record=json.loads(blob)
    s=inspect(record,bank,lin)
    def corruption(mod):
        r=copy.deepcopy(record);mod(r)
        try:inspect(r,bank,lin)
        except AssertionError:return True
        return False
    controls={'source-key':corruption(lambda r:r['test_ids'].__setitem__(0,'bad')),'label':corruption(lambda r:r['test_labels'].__setitem__(0,99)),'threshold':corruption(lambda r:next(iter(r['thresholds'].values())).__setitem__('threshold',.123)),'extra-call':corruption(lambda r:r['partial']['margin'].__setitem__('calls',99999)),'decision':corruption(lambda r:r['partial']['value']['predictions'].__setitem__(0,99)),'overlap':corruption(lambda r:r['cal_ids'].__setitem__(0,r['test_ids'][0]))}
    assert all(controls.values())
    a=s['individual_pair'][s['primary']]['classification'];b=s['individual_pair'][s['pair']]['classification'];rand=sum(s['partial'][f'hash-{i}']['metrics']['pooled']['balanced'] for i in range(8))/8
    choices={k:s['partial'][k]['metrics']['pooled']['balanced'] for k in ('margin','value')}
    gates={'full_gain':b['pooled']['balanced']>=a['pooled']['balanced']+.02,'venue_retention':all(b[v]['balanced']>=a[v]['balanced']-.02 for v in a if v not in ('pooled','macro_balanced')),'partial_gain':any(x>=rand+.02 and x>=a['pooled']['balanced'] for x in choices.values()),'authority':True,'repeat':True}
    summary=s|{'lineage':lin,'random_mean_balanced':rand,'gates':gates,'controls':controls,'timing':json.loads((out/'timing.json').read_text()),'repeat_timing':json.loads((repeat/'timing.json').read_text()),'audit_s':time.perf_counter()-start,'audit_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({'cal_n':s['cal_n'],'test_n':s['test_n'],'primary':s['primary'],'pair':s['pair'],'gates':gates,'random':rand,'strategies':choices,'lineage':lin},indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('data',type=Path);a.add_argument('out',type=Path);a.add_argument('repeat',type=Path);p=a.parse_args();audit(p.data,p.out,p.repeat)
