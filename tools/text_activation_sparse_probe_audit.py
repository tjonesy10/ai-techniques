"""Independent X109 source, array, classifier and receipt audit (local only)."""
import argparse,copy,csv,hashlib,json,unicodedata
from collections import defaultdict
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import normalize

LABELS=['card_arrival','card_delivery_estimate','declined_card_payment','pending_card_payment','declined_cash_withdrawal','pending_cash_withdrawal','card_payment_not_recognised','cash_withdrawal_not_recognised']

def source(root):
    by=defaultdict(list)
    hashes={}
    for p in sorted(root.glob('*')):
        if p.name in ('train.csv','test.csv','categories.json'):hashes[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
    for name in ['train','test']:
        with (root/(name+'.csv')).open(encoding='utf-8',newline='') as f:
            rr=csv.reader(f);header=next(rr)
            for i,row in enumerate(rr):
                txt=row[header.index('text')];cat=row[header.index('category')]
                key=''.join(filter(str.isalnum,unicodedata.normalize('NFKC',txt).casefold()))
                if key:by[key].append((name,i,cat,txt))
    out={k:[[] for _ in LABELS] for k in ['train','test']};cross=conflict=0
    for key,items in by.items():
        sp={r[0] for r in items};cat={r[2] for r in items}
        cross+=len(sp)>1;conflict+=len(cat)>1
        if len(sp)!=1 or len(cat)!=1:continue
        name,i,lab,txt=min(items,key=lambda t:t[1])
        if lab in LABELS:
            j=LABELS.index(lab);h=hashlib.sha256(('X109:'+key).encode()).hexdigest()
            out[name][j].append((h,i,txt))
    records={};texts={}
    for name,lists in out.items():
        records[name]=[];texts[name]=[]
        for j,v in enumerate(lists):
            n=20 if name=='test' else 80 if j<6 else 8
            for h,i,txt in sorted(v)[:n]:
                records[name].append({'hash':h,'id':f'{name}:{i}','label':j});texts[name].append(txt)
    return records,texts,hashes,{'cross_groups':cross,'conflict_groups':conflict}

def close(a,b): np.testing.assert_allclose(a,b,rtol=2e-4,atol=2e-5)
def metrics(y,p):
    c=np.zeros((8,8),int)
    for t,s in zip(y,p,strict=True): c[t,s]+=1
    r=np.diag(c)/c.sum(1);f=2*np.diag(c)/(c.sum(1)+c.sum(0))
    return {'confusion':c,'macro_f1':f.mean(),'rare_recall':r[6:].mean(),'common_recall':r[:6].mean(),'accuracy':np.trace(c)/c.sum()}

def check_receipt(r,expected,hashes,groups,predictions,nnz):
    assert r['source_hashes']==hashes and r['group_counts']==groups
    assert r['splits']==expected
    for name,n in nnz.items():close(r['reps'][name]['nnz'],n)
    for (budget,name),p in predictions.items():
        q=r['results'][budget][name];assert q['pred']==p.tolist()
        for k,v in metrics([x['label'] for x in expected['test']],p).items():close(q[k],v)

def audit(root,out):
    expected,texts,hashes,groups=source(root)
    assert len(expected['train'])==496 and len(expected['test'])==160
    assert not ({r['hash'] for r in expected['train']} & {r['hash'] for r in expected['test']})
    r=json.loads((out/'receipt.json').read_text());a=np.load(out/'arrays.npz')
    raw=a['raw'];assert raw.shape==(656,576) and np.isfinite(raw).all()
    for i in [0,1,2,3,496,497,498,499]:
        mask=a[f'spot_{i}_mask'].astype(bool);h=a[f'spot_{i}_hidden']
        close(h[mask].astype('float64').mean(0),raw[i]);assert mask.sum()==r['tokens'][i]
    mean=raw[:496].mean(0);close(a['mean'],mean)
    rms=np.sqrt(((raw[:496]-mean)**2).mean());close(a['rms'],rms)
    dense=(raw-mean)/rms;close(dense,a['dense_code'])
    codes={'dense':dense,'pca':(dense-a['pca_mean'])@a['pca_basis'],'projection':dense@a['projection_w']}
    close(a['pca_mean'],dense[:496].mean(0));close(a['pca_basis'].T@a['pca_basis'],np.eye(64))
    w=np.random.default_rng(1090).normal(size=(576,64)).astype('float32');w/=np.linalg.norm(w,axis=0);close(w,a['projection_w'])
    for name in ['random','topk','l1','l1-top16']:
        base='l1' if name.startswith('l1') else name
        z=np.maximum(0,dense@a[base+'_encoder.weight'].T+a[base+'_encoder.bias'])
        if name!='l1':
            idx=np.argpartition(z,-16,axis=1)[:,-16:];zz=np.zeros_like(z);np.put_along_axis(zz,idx,np.take_along_axis(z,idx,axis=1),axis=1);z=zz
        codes[name]=z
        rec=z@a[base+'_decoder.weight'].T+a[base+'_decoder.bias'];close(rec,a[name+'_rec'])
        ev=1-np.sum((rec[496:]-dense[496:])**2)/np.sum((dense[496:]-dense[496:].mean(0))**2);close(ev,r['reps'][name]['ev'])
    y=np.asarray([x['label'] for x in expected['train']]);truth=np.asarray([x['label'] for x in expected['test']])
    assert np.array_equal(y,a['labels']) and np.array_equal(truth,a['truth'])
    nnz={};predictions={}
    for name,z in codes.items():
        close(z,a[name+'_code']);nnz[name]=np.count_nonzero(z[496:],axis=1).mean()
    for budget in ['136','496']:
        support=[i for j in range(8) for i in np.where(y==j)[0][:20 if budget=='136' and j<6 else 80 if j<6 else 8]]
        assert len(support)==int(budget)
        for name in [*codes,'char']:
            if name=='char':
                ve=TfidfVectorizer(analyzer='char',ngram_range=(3,5),sublinear_tf=True)
                tr=ve.fit_transform([texts['train'][i] for i in support]);te=ve.transform(texts['test'])
            else:
                # Independently reconstructed values can differ by floating-point
                # roundoff; replay fit on candidate representation after checking it.
                z=a[name+'_code'];tr=normalize(z[support]);te=normalize(z[496:])
            clf=LogisticRegression(C=1,class_weight='balanced',max_iter=1000,random_state=1090).fit(tr,y[support])
            predictions[budget,name]=clf.predict(te)
    check_receipt(r,expected,hashes,groups,predictions,nnz)
    controls=[]
    for name in ['group','label','prediction','rare_metric','nnz','missing_row']:
        bad=copy.deepcopy(r)
        if name=='group':bad['splits']['train'][0]['hash']='bad'
        elif name=='label':bad['splits']['test'][0]['label']=1
        elif name=='prediction':bad['results']['136']['topk']['pred'][0]=(bad['results']['136']['topk']['pred'][0]+1)%8
        elif name=='rare_metric':bad['results']['136']['topk']['rare_recall']+=.1
        elif name=='nnz':bad['reps']['topk']['nnz']+=1
        else:bad['splits']['test'].pop()
        try:check_receipt(bad,expected,hashes,groups,predictions,nnz)
        except AssertionError:controls.append(name)
        else:raise RuntimeError('corruption accepted '+name)
    d={'source_rows':656,'mean_pool_spots':8,'representation_rows':len(codes)*656,'replayed_predictions':len(predictions)*160,'controls_rejected':controls,'arrays_sha256':hashlib.sha256((out/'arrays.npz').read_bytes()).hexdigest(),'receipt_sha256':hashlib.sha256((out/'receipt.json').read_bytes()).hexdigest()}
    (out/'audit.json').write_text(json.dumps(d,indent=2)+'\n');print(d)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);z=p.parse_args();audit(z.source,z.out)
