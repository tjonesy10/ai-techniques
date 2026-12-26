"""X110: frozen decoder and dedicated text embedding classifiers; local-only receipts."""
import argparse,csv,hashlib,json,resource,time,unicodedata
from collections import defaultdict
from pathlib import Path
import numpy as np
import onnxruntime as ort
import torch
from tokenizers import Tokenizer
from transformers import AutoTokenizer,AutoModelForCausalLM
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import normalize
from sklearn.metrics import confusion_matrix,f1_score

ROOT=Path(__file__).resolve().parents[1]
LABELS=['card_payment_fee_charged','cash_withdrawal_charge','transfer_fee_charged','card_payment_wrong_exchange_rate','wrong_exchange_rate_for_cash_withdrawal','exchange_charge','extra_charge_on_statement','transaction_charged_twice']
HASH={'train.csv':'b06e26ac675513959a63135f11b94ea7786ed02da65db93a5650d8838cbc664b','test.csv':'d12d6e3bc4c3103966ae786dc435913c0c563dfa328f5a3646d0e62cfeeb474d','categories.json':'53261da888122daf2d120d925458631d9619e15d82e56052e7a42e535ce32b63'}
N=496;T=240;SPOTS=(0,1,2,3,496,497,498,499)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verify_assets(source,smol,assets):
    for name,h in HASH.items():
        if sha(source/name)!=h:raise ValueError('source hash mismatch '+name)
    for root,manifest,filter_fn in [(smol,ROOT/'runs/X106-dev-001/assets.json',lambda x:True),(assets,ROOT/'runs/X99-heldout-001/assets.json',lambda x:x.startswith(('mini','modern')))]:
        for name,v in json.loads(manifest.read_text()).items():
            if filter_fn(name) and ((root/name).stat().st_size!=v['bytes'] or sha(root/name)!=v['sha256']):raise ValueError('asset hash mismatch '+name)
def rows(source):
    groups=defaultdict(list)
    for split in ['train','test']:
        with (source/(split+'.csv')).open(newline='',encoding='utf-8') as f:
            for i,r in enumerate(csv.DictReader(f)):
                key=''.join(c for c in unicodedata.normalize('NFKC',r['text']).casefold() if c.isalnum())
                if key:groups[key].append((split,i,r['category'],r['text']))
    good={k:defaultdict(list) for k in ['train','test']};cross=conflict=0
    for key,v in groups.items():
        a,b=len({z[0] for z in v})>1,len({z[2] for z in v})>1;cross+=a;conflict+=b
        if a or b:continue
        s,i,l,t=min(v,key=lambda z:z[1])
        if l in LABELS:
            good[s][l].append({'id':f'{s}:{i}','hash':hashlib.sha256(('X110:'+key).encode()).hexdigest(),'label':LABELS.index(l),'text':t})
    result={}
    for s in good:
        result[s]=[]
        for j,l in enumerate(LABELS):
            v=sorted(good[s][l],key=lambda z:(z['hash'],int(z['id'].split(':')[1])))
            n=30 if s=='test' else 80 if j<6 else 8
            if len(v)<n:raise ValueError('insufficient '+l)
            result[s].extend(v[:n])
    return result,{'cross_groups':cross,'conflict_groups':conflict}
def smol_extract(path,texts,cut):
    start=time.perf_counter();tok=AutoTokenizer.from_pretrained(path,trust_remote_code=False,local_files_only=True);tok.padding_side='right'
    m=AutoModelForCausalLM.from_pretrained(path,trust_remote_code=False,local_files_only=True,dtype=torch.float32,use_safetensors=True);m.eval()
    setup=time.perf_counter()-start;blocks={k:[] for k in ['smol8','smol15','smolfinal']};spots={};times=[];counts=[]
    with torch.inference_mode():
        for lo,hi in [(0,cut),(cut,len(texts))]:
            st=time.perf_counter();tokens=0
            for i in range(lo,hi,8):
                q=tok(texts[i:min(i+8,hi)],padding=True,add_special_tokens=False,return_tensors='pt')
                mask=q['attention_mask']
                if q['input_ids'].shape[1]>128:raise ValueError('decoder token cap')
                o=m.model(**q,output_hidden_states=True,use_cache=False).hidden_states;tokens+=int(mask.sum())
                for k,j in [('smol8',8),('smol15',15),('smolfinal',-1)]:
                    h=o[j];v=(h*mask.unsqueeze(-1)).sum(1)/mask.sum(1).unsqueeze(1);blocks[k].append(v.numpy())
                    for r in range(len(h)):
                        if i+r in SPOTS:spots[f'{k}_{i+r}_h']=h[r].numpy();spots[f'{k}_{i+r}_m']=mask[r].numpy()
            times.append(time.perf_counter()-st);counts.append(tokens)
    return {k:np.concatenate(v) for k,v in blocks.items()},spots,{'setup_s':setup,'train_extract_s':times[0],'test_extract_s':times[1],'tokens':counts,'model_bytes':sum(p.stat().st_size for p in path.glob('*.safetensors'))}
def onnx_extract(path,name,texts,cut):
    start=time.perf_counter();tok=Tokenizer.from_file(str(path/(name+'-tokenizer.json')))
    tok.no_truncation();pad=json.loads((path/(name+'-config.json')).read_text())['pad_token_id'];tok.enable_padding(direction='right',pad_id=pad,pad_token=tok.id_to_token(pad))
    opts=ort.SessionOptions();opts.intra_op_num_threads=4;opts.inter_op_num_threads=1
    m=ort.InferenceSession(str(path/(name+'.onnx')),sess_options=opts,providers=['CPUExecutionProvider']);setup=time.perf_counter()-start
    pref='classification: ' if name=='modern' else '';blocks=[];spots={};times=[];counts=[]
    attr={'input_ids':'ids','attention_mask':'attention_mask','token_type_ids':'type_ids'}
    for lo,hi in [(0,cut),(cut,len(texts))]:
        st=time.perf_counter();tokens=0
        for i in range(lo,hi,16):
            e=tok.encode_batch([pref+t for t in texts[i:min(i+16,hi)]])
            q={v.name:np.asarray([getattr(x,attr[v.name]) for x in e],dtype='int64') for v in m.get_inputs()}
            mask=q['attention_mask']
            if mask.shape[1]>128:raise ValueError('encoder token cap')
            h=m.run([m.get_outputs()[0].name],q)[0];v=(h*mask[:,:,None]).sum(1)/mask.sum(1)[:,None]
            blocks.append(v.astype('float32'));tokens+=int(mask.sum())
            for r in range(len(h)):
                if i+r in SPOTS:spots[f'{name}_{i+r}_h']=h[r];spots[f'{name}_{i+r}_m']=mask[r]
        times.append(time.perf_counter()-st);counts.append(tokens)
    return np.concatenate(blocks),spots,{'setup_s':setup,'train_extract_s':times[0],'test_extract_s':times[1],'tokens':counts,'model_bytes':(path/(name+'.onnx')).stat().st_size}
def features(raw):
    reps={};params={};meta={}
    for name,z in raw.items():
        if name.startswith('smol'):
            st=time.perf_counter();mu=z[:N].mean(0);sd=z[:N].std(0);floor=max(1e-6,.01*float(np.median(sd[sd>0])));sd=np.maximum(sd,floor);fs=time.perf_counter()-st
            params[name+'_mean']=mu;params[name+'_scale']=sd
            for suffix in ['raw','center','standard']:
                st=time.perf_counter();x=z if suffix=='raw' else z-mu if suffix=='center' else (z-mu)/sd
                key=name+'-'+suffix;reps[key]=normalize(x);meta[key]={'model':'smol','transform_s':time.perf_counter()-st+(fs if suffix!='raw' else 0),'normalization_bytes':0 if suffix=='raw' else mu.nbytes if suffix=='center' else mu.nbytes+sd.nbytes,'dim':z.shape[1]}
        else:
            for dim in ([768,256,128] if name=='modern' else [384]):
                st=time.perf_counter();key=f'{name}{dim}';reps[key]=normalize(z[:,:dim]);meta[key]={'model':name,'transform_s':time.perf_counter()-st,'normalization_bytes':0,'dim':dim}
    return reps,params,meta
def probe(z,texts,y,truth,ids):
    st=time.perf_counter();voc=0
    if z is None:
        ve=TfidfVectorizer(analyzer='char',ngram_range=(3,5),sublinear_tf=True)
        tr=ve.fit_transform([texts[i] for i in ids]);te=ve.transform(texts[N:])
        voc=sum(len(t.encode())+4 for t in ve.vocabulary_)+ve.idf_.nbytes
    else:tr=z[ids];te=z[N:]
    clf=LogisticRegression(C=1,class_weight='balanced',max_iter=1000,random_state=1100).fit(tr,y[ids]);fit=time.perf_counter()-st
    st=time.perf_counter();pred=clf.predict(te);score=time.perf_counter()-st
    c=confusion_matrix(truth,pred,labels=np.arange(8));rec=c.diagonal()/c.sum(1)
    return {'pred':pred.tolist(),'confusion':c.tolist(),'macro_f1':float(f1_score(truth,pred,average='macro')),'rare_recall':float(rec[6:].mean()),'common_recall':float(rec[:6].mean()),'accuracy':float(np.mean(pred==truth)),'fit_s':fit,'score_s':score,'probe_bytes':clf.coef_.nbytes+clf.intercept_.nbytes,'vocabulary_bytes_floor':voc}
def run(src,smol,assets,out):
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.use_deterministic_algorithms(True)
    st=time.perf_counter();verify_assets(src,smol,assets);verified_s=time.perf_counter()-st
    s,groups=rows(src);assert len(s['train'])==N and len(s['test'])==T
    texts=[r['text'] for r in s['train']+s['test']];y=np.asarray([r['label'] for r in s['train']]);truth=np.asarray([r['label'] for r in s['test']])
    raw,spots,info=smol_extract(smol,texts,N);models={'smol':info}
    for name in ['mini','modern']:
        raw[name],zz,models[name]=onnx_extract(assets,name,texts,N);spots.update(zz)
    reps,params,meta=features(raw);results={}
    for k in [136,496]:
        ids=np.concatenate([np.where(y==j)[0][:20 if k==136 and j<6 else 80 if j<6 else 8] for j in range(8)]);assert len(ids)==k
        results[str(k)]={name:probe(z,texts,y,truth,ids) for name,z in reps.items()}
        results[str(k)]['char']=probe(None,texts,y,truth,ids)
    out.mkdir(exist_ok=True,parents=True)
    np.savez_compressed(out/'arrays.npz',**raw,**spots,**params,**{name+'_rep':v for name,v in reps.items()},labels=y,truth=truth)
    r={'source_hashes':HASH,'groups':groups,'splits':{k:[{q:v[q] for q in ('id','hash','label')} for v in vs] for k,vs in s.items()},'verified_s':verified_s,'models':models,'reps':meta,'results':results,'elapsed_s':time.perf_counter()-st,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (out/'receipt.json').write_text(json.dumps(r,separators=(',',':')))
    print({k:{q:(v['macro_f1'],v['rare_recall']) for q,v in z.items()} for k,z in results.items()})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('smol',type=Path);p.add_argument('assets',type=Path);p.add_argument('out',type=Path);z=p.parse_args();run(z.source,z.smol,z.assets,z.out)
