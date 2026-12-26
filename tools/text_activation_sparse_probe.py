"""X109: real frozen activation extraction and rare-intent probes; local receipts only."""
import argparse,csv,hashlib,json,resource,time,unicodedata
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from transformers import AutoTokenizer,AutoModelForCausalLM
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix,f1_score
from sklearn.preprocessing import normalize
CLASSES=['card_arrival','card_delivery_estimate','declined_card_payment','pending_card_payment','declined_cash_withdrawal','pending_cash_withdrawal','card_payment_not_recognised','cash_withdrawal_not_recognised']
HASH={'train.csv':'b06e26ac675513959a63135f11b94ea7786ed02da65db93a5650d8838cbc664b','test.csv':'d12d6e3bc4c3103966ae786dc435913c0c563dfa328f5a3646d0e62cfeeb474d','categories.json':'53261da888122daf2d120d925458631d9619e15d82e56052e7a42e535ce32b63'}
SEED=1090;D=576;M=768;K=16
def grouped(text):return ''.join(c for c in unicodedata.normalize('NFKC',text).casefold() if c.isalnum())
def rows(path):
    for n,h in HASH.items():
        if hashlib.sha256((path/n).read_bytes()).hexdigest()!=h:raise ValueError('source hash mismatch')
    groups={}
    for split in ('train','test'):
        with (path/(split+'.csv')).open(newline='',encoding='utf8') as f:
            for i,r in enumerate(csv.DictReader(f)):
                key=grouped(r['text'])
                if key:groups.setdefault(key,[]).append((split,i,r['category'],r['text']))
    filtered={'train':[],'test':[]};cross=conflict=0
    for key,z in groups.items():
        cross+=int(len({r[0] for r in z})>1);conflict+=int(len({r[2] for r in z})>1)
        if len({r[0] for r in z})>1 or len({r[2] for r in z})>1:continue
        split,i,label,txt=min(z,key=lambda r:r[1])
        if label not in CLASSES:continue
        filtered[split].append(dict(id=f'{split}:{i}',hash=hashlib.sha256(('X109:'+key).encode()).hexdigest(),label=CLASSES.index(label),text=txt))
    result={}
    for split in filtered:
        chosen=[]
        for j in range(8):
            s=sorted((r for r in filtered[split] if r['label']==j),key=lambda r:(r['hash'],int(r['id'].split(':')[1])))
            n=20 if split=='test' else (80 if j<6 else 8)
            if len(s)<n:raise ValueError(f'not enough unique groups {split} {CLASSES[j]} {len(s)}')
            chosen+=s[:n]
        result[split]=chosen
    return result,{'cross_groups':cross,'conflict_groups':conflict}
def extract(model_path,items):
    st=time.perf_counter();tok=AutoTokenizer.from_pretrained(model_path,trust_remote_code=False,local_files_only=True);tok.padding_side='right'
    m=AutoModelForCausalLM.from_pretrained(model_path,trust_remote_code=False,local_files_only=True,dtype=torch.float32,use_safetensors=True);m.eval()
    setup=time.perf_counter()-st;start=time.perf_counter();emb=[];tokens=[];spots={}
    with torch.inference_mode():
        for i in range(0,len(items),8):
            q=tok([r['text'] for r in items[i:i+8]],padding=True,add_special_tokens=False,return_tensors='pt')
            if q['input_ids'].shape[1]>128:raise ValueError('text token cap')
            h=m.model(**q,output_hidden_states=True,use_cache=False).hidden_states[15];mask=q['attention_mask']
            pooled=(h*mask.unsqueeze(-1)).sum(1)/mask.sum(1).unsqueeze(1)
            emb.append(pooled.numpy());tokens.extend(mask.sum(1).tolist())
            for j in range(len(h)):
                if i+j in (0,1,2,3,496,497,498,499):
                    spots[f'spot_{i+j}_hidden']=h[j].numpy();spots[f'spot_{i+j}_mask']=mask[j].numpy()
    return np.concatenate(emb),tokens,spots,setup,time.perf_counter()-start
class SAE(nn.Module):
    def __init__(self):
        super().__init__();torch.manual_seed(SEED);w=F.normalize(torch.randn(D,M),dim=0)
        self.encoder=nn.Linear(D,M);self.decoder=nn.Linear(M,D)
        with torch.no_grad():self.encoder.weight.copy_(w.T);self.decoder.weight.copy_(w);self.encoder.bias.zero_();self.decoder.bias.zero_()
    def encode(self,x,top):
        z=self.encoder(x).relu()
        if top:
            v,i=torch.topk(z,K,dim=-1);z=torch.zeros_like(z).scatter(1,i,v)
        return z
    def forward(self,x,top):
        z=self.encode(x,top);return z,self.decoder(z)
def fit(a,kind):
    m=SAE()
    if kind=='random':return m,0.
    st=time.perf_counter();o=torch.optim.AdamW(m.parameters(),lr=.001,weight_decay=0);rng=np.random.default_rng(SEED)
    v=torch.from_numpy(a)
    for _ in range(50):
        ix=rng.permutation(len(v))
        for start in range(0,len(v),64):
            x=v[ix[start:start+64]];z,y=m(x,kind=='topk')
            loss=F.mse_loss(y,x)+(0 if kind=='topk' else .005*z.sum(1).mean()/16)
            o.zero_grad(set_to_none=True);loss.backward();o.step()
            with torch.no_grad():m.decoder.weight.copy_(F.normalize(m.decoder.weight,dim=0))
    return m,time.perf_counter()-st
def probe(train,test,labels,truth,indices,kind,rawtrain=None,rawtest=None):
    st=time.perf_counter()
    if kind=='char':
        ve=TfidfVectorizer(analyzer='char',ngram_range=(3,5),sublinear_tf=True)
        tr=ve.fit_transform([rawtrain[i] for i in indices]);te=ve.transform(rawtest)
    else:
        tr=normalize(train[indices]);te=normalize(test)
    clf=LogisticRegression(C=1,class_weight='balanced',max_iter=1000,random_state=SEED)
    clf.fit(tr,labels[indices]);fit=time.perf_counter()-st
    st=time.perf_counter();pred=clf.predict(te);score=time.perf_counter()-st
    c=confusion_matrix(truth,pred,labels=np.arange(8));rec=c.diagonal()/c.sum(1)
    return dict(pred=pred.tolist(),confusion=c.tolist(),macro_f1=float(f1_score(truth,pred,average='macro')),
                rare_recall=float(rec[6:].mean()),common_recall=float(rec[:6].mean()),accuracy=float(np.mean(pred==truth)),
                fit_s=fit,score_s=score,probe_bytes=clf.coef_.nbytes+clf.intercept_.nbytes)
def run(source,model,out):
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.use_deterministic_algorithms(True)
    started=time.perf_counter();split,counts=rows(source);tr=split['train'];te=split['test'];assert len(tr)==496 and len(te)==160
    raw,tokens,spots,load_s,extract_s=extract(model,tr+te)
    mean=raw[:496].mean(0);center=raw-mean;rms=float(np.sqrt(np.mean(center[:496]**2)));a=center/rms;train=a[:496];test=a[496:]
    y=np.array([r['label'] for r in tr]);truth=np.array([r['label'] for r in te])
    arr={'raw':raw,'mean':mean,'rms':np.array(rms),'labels':y,'truth':truth,**spots};reps={'dense':a};meta={'dense':dict(fit_s=0.,score_s=0.,bytes=0,nnz=float(np.count_nonzero(test,axis=1).mean()))}
    st=time.perf_counter();pcamean=train.mean(0);_,_,vh=np.linalg.svd(train-pcamean,full_matrices=False);basis=vh[:64].T.copy();fit_s=time.perf_counter()-st
    st=time.perf_counter();code=(a-pcamean)@basis;score=time.perf_counter()-st
    reps['pca']=code;arr['pca_mean']=pcamean;arr['pca_basis']=basis;meta['pca']=dict(fit_s=fit_s,score_s=score,bytes=basis.nbytes+pcamean.nbytes,nnz=float(np.count_nonzero(code[496:],axis=1).mean()))
    rng=np.random.default_rng(SEED);w=rng.normal(size=(D,64)).astype(np.float32);w/=np.linalg.norm(w,axis=0)
    st=time.perf_counter();reps['projection']=a@w;score=time.perf_counter()-st;arr['projection_w']=w
    meta['projection']=dict(fit_s=0.,score_s=score,bytes=w.nbytes,nnz=float(np.count_nonzero(reps['projection'][496:],axis=1).mean()))
    for kind in ('random','topk','l1'):
        m,fs=fit(train,kind)
        weights={k:v.detach().numpy().copy() for k,v in m.state_dict().items()}
        arr.update({kind+'_'+k:v for k,v in weights.items()})
        for label,top in [(kind,kind!='l1')]+([('l1-top16',True)] if kind=='l1' else []):
            st=time.perf_counter()
            with torch.inference_mode():z,rec=m(torch.from_numpy(a),top);z=z.numpy();rec=rec.numpy()
            ss=time.perf_counter()-st;reps[label]=z;arr[label+'_rec']=rec
            ev=1-float(np.sum((rec[496:]-test)**2)/np.sum((test-test.mean(0))**2))
            meta[label]=dict(fit_s=fs,score_s=ss,bytes=sum(v.nbytes for v in weights.values()),
                             encoder_bytes=weights['encoder.weight'].nbytes+weights['encoder.bias'].nbytes,ev=ev,nnz=float(np.count_nonzero(z[496:],axis=1).mean()))
        del m
    results={}
    for k in (136,496):
        indices=np.concatenate([np.flatnonzero(y==j)[:(20 if k==136 and j<6 else 80 if j<6 else 8)] for j in range(8)])
        assert len(indices)==k
        results[str(k)]={}
        for name,v in reps.items():
            results[str(k)][name]=probe(v[:496],v[496:],y,truth,indices,name)
        results[str(k)]['char']=probe(None,None,y,truth,indices,'char',[r['text'] for r in tr],[r['text'] for r in te])
    arr.update({k+'_code':v for k,v in reps.items()})
    out.mkdir(parents=True,exist_ok=True);np.savez_compressed(out/'arrays.npz',**arr)
    receipt=dict(source_hashes=HASH,group_counts=counts,splits={k:[{j:r[j] for j in ('id','hash','label')} for r in v] for k,v in split.items()},tokens=tokens,setup_s=load_s,extraction_s=extract_s,
                 reps=meta,results=results,elapsed_s=time.perf_counter()-started,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/'receipt.json').write_text(json.dumps(receipt,separators=(',',':')))
    print({k:{q:(v['macro_f1'],v['rare_recall']) for q,v in r.items()} for k,r in results.items()})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('model',type=Path);p.add_argument('out',type=Path)
    z=p.parse_args();run(z.source,z.model,z.out)
