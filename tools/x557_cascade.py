"""Frozen lexical-first cascade. All outputs are offline proposals."""
import argparse, json, hashlib, time, resource
from pathlib import Path
from x556_intent import (source_pins, load_rows, norm, sha, blob, CLASSES,
                         DESCRIPTIONS, MODEL, MODEL_HASH, rank)
OOS = ['freeze_account','pin_change','bill_balance','report_fraud','order_checks']

def rows(root):
    old=load_rows(root)
    seen={row['id'] for row in old}
    groups={}
    for p,h in source_pins().items():
        if p=='LICENSE':continue
        raw=(root/p).read_bytes()
        if blob(raw)!=h: raise ValueError(p)
        label=p.split('/')[1]; split=Path(p).stem.split('_')[0]
        for i,r in enumerate(json.loads(raw)[label]):
            text=''.join(x['text'] for x in r['data'])
            groups.setdefault(norm(text),[]).append((split,label,i,text))
    out=[]
    for label in CLASSES:
        eligible=[v[0] for k,v in groups.items() if len({r[:2] for r in v})==1
                  and v[0][:2]==('validate',label) and sha(k) not in seen]
        selected=sorted(eligible,key=lambda r:sha('X557|'+norm(r[3])))[:50]
        if len(selected)!=50:raise ValueError('insufficient')
        out.extend(dict(split=s,label=l,index=i,text=t,id=sha(norm(t))) for s,l,i,t in selected)
    raw=(root/'clinc.json').read_bytes()
    if blob(raw)!='7a7b26c5f2dfbbf213f3e67d2dd0727e1af545aa' or blob((root/'clinc-license').read_bytes())!='1a16e05564d2aaa880bbe9e506a0a0226d8742cc':raise ValueError('clinc pins')
    external={}
    for i,(t,l) in enumerate(json.loads(raw)['test']):
        if l in OOS and norm(t) not in groups:external.setdefault(norm(t),[]).append((i,t,l))
    for label in OOS:
        selected=sorted([v[0] for v in external.values() if {r[2] for r in v}=={label}],key=lambda r:sha('X557|'+norm(r[1])))[:10]
        if len(selected)!=10:raise ValueError('insufficient controls')
        out.extend(dict(split='clinc',label=l,index=i,text=t,id=sha(norm(t))) for i,t,l in selected)
    return old[:140],out

def margin(s):
    a,b=rank(s)[:2]
    return s[a]-s[b]
def nli_decision(logits):
    s=[b-max(a,c) for a,b,c in logits]
    return rank(s)[0] if max(s)>=0 and margin(s)>=1 else None

def main(root,out):
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold
    start=time.perf_counter(); cpu=time.process_time()
    train,test=rows(root)
    source_cpu=time.process_time()-cpu
    t=time.perf_counter(); c=time.process_time()
    txt=[r['text'] for r in train]; y=np.array([CLASSES.index(r['label']) for r in train])
    def fit(idx):
        v=TfidfVectorizer(analyzer='char',ngram_range=(2,5),lowercase=True)
        x=v.fit_transform([txt[i] for i in idx])
        return v,LogisticRegression(C=4,max_iter=1000,random_state=556).fit(x,y[idx])
    oof=[None]*len(y)
    for tr,va in StratifiedKFold(7,shuffle=True,random_state=557).split(txt,y):
        v,m=fit(tr)
        for i,s in zip(va,m.decision_function(v.transform([txt[i] for i in va])).tolist()):
            oof[i]=s
    threshold=sorted(margin(s) for s in oof)[27]
    v,m=fit(np.arange(len(y)))
    lexical=m.decision_function(v.transform([r['text'] for r in test])).tolist()
    for r,s in zip(test,lexical):
        r['lex_scores']=s;r['lexical']=rank(s)[0]
        r['route']=margin(s)<threshold
        r['selective']=None if r['route'] else r['lexical']
    lexical_cpu=time.process_time()-c; lexical_wall=time.perf_counter()-t
    c=time.process_time();t=time.perf_counter()
    if hashlib.sha256((root/MODEL).read_bytes()).hexdigest()!=MODEL_HASH or (root/MODEL).stat().st_size!=87377068:raise ValueError('model pin')
    for name,b in [('config.json','855bc825dc75ef9bc0a33ca9619d2870531d4274'),('tokenizer.json','12cc2e86bad0e731393847b017b32a7405ebd4f8')]:
        if blob((root/name).read_bytes())!=b:raise ValueError(name)
    cfg=json.loads((root/'config.json').read_bytes())
    if cfg['id2label']!={'0':'contradiction','1':'entailment','2':'neutral'} or cfg.get('auto_map'):raise ValueError('config')
    tok=Tokenizer.from_file(str(root/'tokenizer.json'));tok.no_truncation();tok.enable_padding(pad_id=0,pad_token='[PAD]')
    opts=ort.SessionOptions();opts.intra_op_num_threads=4;opts.inter_op_num_threads=1
    session=ort.InferenceSession(str(root/MODEL),sess_options=opts,providers=['CPUExecutionProvider'])
    inputs={x.name for x in session.get_inputs()}
    model_cpu=time.process_time()-c; model_wall=time.perf_counter()-t
    def forward(records,key):
        pairs=[(r['text'],'The user wants to '+d+'.') for r in records for d in DESCRIPTIONS]
        arrays=[]
        for i in range(0,len(pairs),32):
            batch=tok.encode_batch(pairs[i:i+32])
            if max(len(x.ids) for x in batch)>128:raise ValueError('context cap')
            args={'input_ids':np.array([x.ids for x in batch],dtype=np.int64),'attention_mask':np.array([x.attention_mask for x in batch],dtype=np.int64),'token_type_ids':np.array([x.type_ids for x in batch],dtype=np.int64)}
            a=session.run(None,{k:args[k] for k in inputs})[0]
            if a.shape!=(len(batch),3) or not np.isfinite(a).all():raise ValueError('shape')
            arrays.extend(a.tolist())
        for i,r in enumerate(records):r[key]=arrays[7*i:7*(i+1)]
        return len(pairs)
    c=time.process_time();t=time.perf_counter()
    routed=forward([r for r in test if r['route']],'routed_logits')
    for r in test:r['cascade']=nli_decision(r['routed_logits']) if r['route'] else r['lexical']
    route_cpu=time.process_time()-c;route_wall=time.perf_counter()-t
    c=time.process_time();t=time.perf_counter()
    full=forward(test,'full_logits')
    for r in test:
        r['full']=nli_decision(r['full_logits'])
        r['ungated']=rank([b-max(a,c) for a,b,c in r['full_logits']])[0]
    full_cpu=time.process_time()-c;full_wall=time.perf_counter()-t
    out.write_text(json.dumps(dict(train=train,oof=oof,threshold=threshold,rows=test,forwards=[routed,full],timing=dict(source_cpu=source_cpu,lexical_cpu=lexical_cpu,lexical_wall=lexical_wall,model_cpu=model_cpu,model_wall=model_wall,route_cpu=route_cpu,route_wall=route_wall,full_cpu=full_cpu,full_wall=full_wall,total_cpu=time.process_time()-cpu,total_wall=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)),allow_nan=False,separators=(',',':'))+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('output',type=Path);a=p.parse_args();main(a.root,a.output)
