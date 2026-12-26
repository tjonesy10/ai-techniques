"""X110 independent grouping, normalization, and closed-set prediction audit."""
import argparse,copy,csv,hashlib,json,time,unicodedata
from collections import defaultdict
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

ROOT=Path(__file__).resolve().parents[1]
LABELS=['card_payment_fee_charged','cash_withdrawal_charge','transfer_fee_charged','card_payment_wrong_exchange_rate','wrong_exchange_rate_for_cash_withdrawal','exchange_charge','extra_charge_on_statement','transaction_charged_twice']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check_assets(smol,assets):
    seen={}
    for root,file,prefix in [(smol,'X106-dev-001',None),(assets,'X99-heldout-001',('mini','modern'))]:
        entries=json.loads((ROOT/'runs'/file/'assets.json').read_text())
        for key,value in entries.items():
            if prefix is not None and not key.startswith(prefix):continue
            h=sha(root/key);assert h==value['sha256'] and (root/key).stat().st_size==value['bytes'];seen[key]=h
    return seen
def source(root):
    hashes={k:sha(root/k) for k in ['train.csv','test.csv','categories.json']}
    by=defaultdict(list)
    for split in ['train','test']:
        with (root/(split+'.csv')).open(encoding='utf-8',newline='') as f:
            it=csv.reader(f);names=next(it)
            for i,row in enumerate(it):
                txt=row[names.index('text')];lab=row[names.index('category')]
                norm=''.join(filter(str.isalnum,unicodedata.normalize('NFKC',txt).casefold()))
                if norm:by[norm].append((split,i,lab,txt))
    cross=conflict=0;bucket=defaultdict(list)
    for key,items in by.items():
        splits={r[0] for r in items};labels={r[2] for r in items}
        cross+=len(splits)>1;conflict+=len(labels)>1
        if len(splits)!=1 or len(labels)!=1:continue
        s,i,lab,txt=sorted(items,key=lambda r:r[1])[0]
        if lab in LABELS:bucket[s,lab].append((hashlib.sha256(('X110:'+key).encode()).hexdigest(),i,txt,key))
    records={};texts={};keys={}
    for s in ['train','test']:
        records[s]=[];texts[s]=[];keys[s]=[]
        for i,lab in enumerate(LABELS):
            n=30 if s=='test' else 80 if i<6 else 8
            for digest,ordn,txt,key in sorted(bucket[s,lab])[:n]:
                records[s].append({'id':f'{s}:{ordn}','hash':digest,'label':i});texts[s].append(txt);keys[s].append(key)
    assert len(records['train'])==496 and len(records['test'])==240 and not set(keys['train'])&set(keys['test'])
    return records,texts,hashes,{'cross_groups':cross,'conflict_groups':conflict}
def near(a,b):np.testing.assert_allclose(a,b,rtol=3e-4,atol=3e-5)
def unit(x):
    norm=np.sqrt(np.sum(x*x,axis=1,keepdims=True));return x/np.where(norm>0,norm,1)
def metrics(truth,pred):
    c=np.zeros((8,8),dtype=int)
    for t,p in zip(truth,pred,strict=True):c[t,p]+=1
    diag=np.diag(c);rec=diag/c.sum(1)
    return {'confusion':c,'macro_f1':np.mean(2*diag/(c.sum(0)+c.sum(1))),'rare_recall':rec[6:].mean(),'common_recall':rec[:6].mean(),'accuracy':diag.sum()/c.sum()}
def check(r,expected,hashes,groups,predictions,truth,dims):
    assert r['splits']==expected and r['source_hashes']==hashes and r['groups']==groups
    assert set(r['reps'])==set(dims)
    for name,value in dims.items():assert r['reps'][name]['dim']==value
    for (b,name),pred in predictions.items():
        q=r['results'][b][name];assert q['pred']==pred.tolist()
        for k,v in metrics(truth,pred).items():near(q[k],v)
def audit(src,smol,assets,out):
    start=time.perf_counter();seen=check_assets(smol,assets);expected,texts,hashes,groups=source(src)
    r=json.loads((out/'receipt.json').read_text());a=np.load(out/'arrays.npz')
    reps={};pool_spots=0
    for name,dim in [('smol8',576),('smol15',576),('smolfinal',576),('mini',384),('modern',768)]:
        z=a[name];assert z.shape==(736,dim) and np.isfinite(z).all()
        for i in [0,1,2,3,496,497,498,499]:
            h=a[f'{name}_{i}_h'];m=a[f'{name}_{i}_m'].astype(bool);near(h[m].astype('float64').mean(0),z[i]);pool_spots+=1
        if name.startswith('smol'):
            mu=z[:496].astype('float64').mean(0);sd=z[:496].astype('float64').std(0);sd=np.maximum(sd,max(1e-6,0.01*np.median(sd[sd>0])))
            near(mu,a[name+'_mean']);near(sd,a[name+'_scale'])
            reps[name+'-raw']=unit(z);reps[name+'-center']=unit(z-a[name+'_mean']);reps[name+'-standard']=unit((z-a[name+'_mean'])/a[name+'_scale'])
        else:
            for k in ([768,256,128] if name=='modern' else [384]):reps[f'{name}{k}']=unit(z[:,:k])
    dims={}
    for name,z in reps.items():near(z,a[name+'_rep']);dims[name]=z.shape[1]
    y=np.array([v['label'] for v in expected['train']]);truth=np.array([v['label'] for v in expected['test']]);assert np.array_equal(a['labels'],y) and np.array_equal(a['truth'],truth)
    predictions={}
    for b in ['136','496']:
        take=[i for j in range(8) for i in np.flatnonzero(y==j)[:20 if b=='136' and j<6 else 80 if j<6 else 8]]
        assert len(take)==int(b)
        for name in [*reps,'char']:
            if name=='char':
                ve=TfidfVectorizer(analyzer='char',ngram_range=(3,5),sublinear_tf=True);tr=ve.fit_transform([texts['train'][i] for i in take]);te=ve.transform(texts['test'])
            else:
                z=a[name+'_rep'];tr=z[take];te=z[496:]
            p=LogisticRegression(C=1,class_weight='balanced',max_iter=1000,random_state=1100).fit(tr,y[take]).predict(te)
            predictions[b,name]=p
    check(r,expected,hashes,groups,predictions,truth,dims)
    controls=[]
    for kind in ['label','group','prediction','missing','macro','dimension']:
        d=copy.deepcopy(r)
        if kind=='label':d['splits']['train'][0]['label']=1
        elif kind=='group':d['splits']['test'][0]['hash']='wrong'
        elif kind=='prediction':d['results']['136']['mini384']['pred'][0]=(d['results']['136']['mini384']['pred'][0]+1)%8
        elif kind=='missing':d['splits']['test'].pop()
        elif kind=='macro':d['results']['136']['modern128']['macro_f1']+=.1
        else:d['reps']['modern128']['dim']=129
        try:check(d,expected,hashes,groups,predictions,truth,dims)
        except AssertionError:controls.append(kind)
        else:raise RuntimeError('accepted corruption '+kind)
    result={'source_rows':736,'verified_asset_count':len(seen),'mean_pool_spots':pool_spots,'reconstructed_representation_rows':len(reps)*736,'replayed_predictions':len(predictions)*240,'controls_rejected':controls,'array_sha256':sha(out/'arrays.npz'),'receipt_sha256':sha(out/'receipt.json'),'elapsed_s':time.perf_counter()-start,'scope':'Independent source and numpy feature audit; independent probe fits using verified stored features; not independent transformer implementation.'}
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('smol',type=Path);p.add_argument('assets',type=Path);p.add_argument('out',type=Path);z=p.parse_args();audit(z.source,z.smol,z.assets,z.out)
