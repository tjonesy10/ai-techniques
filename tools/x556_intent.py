"""Frozen pairwise NLI intent qualification; no action execution."""
import argparse, hashlib, json, math, re, resource, time, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLASSES = ['AddToPlaylist','BookRestaurant','GetWeather','PlayMusic','RateBook','SearchCreativeWork','SearchScreeningEvent']
DESCRIPTIONS = ['add a song to a playlist','book a restaurant reservation','get a weather forecast','play music','rate a book','find a creative work','find a movie screening']
MODEL_HASH='21b14751a95520953bfcc607ceeb617de7cbeaeb6d60f4c8966716c743985337'
MODEL='model_quint8_avx2.onnx'
def norm(text):
    return ' '.join(unicodedata.normalize('NFKC',text).casefold().split())
def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()
def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
def source_pins():
    return dict(re.findall(r'^- `([^`]+)`: `([0-9a-f]{40})`$',(ROOT/'docs/compact-intent-qualification-protocol.md').read_text(),re.M))
def load_rows(root):
    all_values={}
    for path,expected in source_pins().items():
        raw=(root/path).read_bytes()
        if blob(raw)!=expected: raise ValueError('source hash '+path)
        if path=='LICENSE': continue
        label=path.split('/')[1]
        split=Path(path).stem.split('_')[0]
        for i,r in enumerate(json.loads(raw)[label]):
            text=''.join(x['text'] for x in r['data'])
            all_values.setdefault(norm(text),[]).append((split,label,i,text))
    # Same-label same-split duplicate: retain first row. Cross-split and
    # cross-label duplicates are excluded entirely.
    unique=[v[0] for v in all_values.values() if len({r[:2] for r in v})==1]
    out=[]
    for split,n in [('train',20),('validate',40)]:
        for label in CLASSES:
            rows=sorted([r for r in unique if r[:2]==(split,label)],key=lambda r:sha('X556|'+split+'|'+norm(r[3])))[:n]
            if len(rows)!=n: raise ValueError('insufficient distinct rows')
            out.extend(dict(split=s, label=l, index=i, text=t,id=sha(norm(t))) for s,l,i,t in rows)
    return out
def rank(scores):
    return sorted(range(len(scores)),key=lambda i:(-scores[i],i))
def offsets(scores,labels):
    result=[0]*7
    for _ in range(2):
        for j in range(7):
            def quality(v):
                trial=result.copy();trial[j]=v
                acc=sum(rank([x+b for x,b in zip(row,trial)])[0]==y for row,y in zip(scores,labels))
                return (-acc,abs(v),v)
            result[j]=min(range(-3,4),key=quality)
    return result
def main(root,output):
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    start=time.perf_counter();cpu=time.process_time()
    if hashlib.sha256((root/MODEL).read_bytes()).hexdigest()!=MODEL_HASH or (root/MODEL).stat().st_size!=87377068:raise ValueError('model pin')
    for name,b in [('config.json','855bc825dc75ef9bc0a33ca9619d2870531d4274'),('tokenizer.json','12cc2e86bad0e731393847b017b32a7405ebd4f8')]:
        if blob((root/name).read_bytes())!=b:raise ValueError(name)
    cfg=json.loads((root/'config.json').read_bytes())
    if cfg['id2label']!={'0':'contradiction','1':'entailment','2':'neutral'} or cfg.get('auto_map'):raise ValueError('config')
    rows=load_rows(root)
    source_cpu=time.process_time()-cpu
    c=time.process_time();t=time.perf_counter()
    tok=Tokenizer.from_file(str(root/'tokenizer.json'))
    tok.no_truncation();tok.enable_padding(pad_id=0,pad_token='[PAD]')
    opts=ort.SessionOptions();opts.intra_op_num_threads=4;opts.inter_op_num_threads=1
    session=ort.InferenceSession(str(root/MODEL),sess_options=opts,providers=['CPUExecutionProvider'])
    load_cpu=time.process_time()-c;load_wall=time.perf_counter()-t
    c=time.process_time();t=time.perf_counter()
    pairs=[(r['text'],'The user wants to '+d+'.') for r in rows for d in DESCRIPTIONS]
    inputs={x.name for x in session.get_inputs()}
    arrays=[]
    for i in range(0,len(pairs),32):
        batch=tok.encode_batch(pairs[i:i+32])
        if max(len(x.ids) for x in batch)>128:raise ValueError('context cap')
        args={'input_ids':np.array([x.ids for x in batch],dtype=np.int64),'attention_mask':np.array([x.attention_mask for x in batch],dtype=np.int64),'token_type_ids':np.array([x.type_ids for x in batch],dtype=np.int64)}
        a=session.run(None,{k:args[k] for k in inputs})[0]
        if a.shape!=(len(batch),3) or not np.isfinite(a).all():raise ValueError('model shape')
        arrays.extend(a.tolist())
    nli_cpu=time.process_time()-c;nli_wall=time.perf_counter()-t
    for i,r in enumerate(rows):
        r['logits']=arrays[7*i:7*(i+1)]
        r['scores']=[b-max(a,c) for a,b,c in r['logits']]
    train=rows[:140];test=rows[140:];y=[CLASSES.index(r['label']) for r in train]
    c=time.process_time()
    bias=offsets([r['scores'] for r in train],y)
    cal_cpu=time.process_time()-c
    c=time.process_time()
    vec=TfidfVectorizer(analyzer='char',ngram_range=(2,5),lowercase=True)
    train_matrix=vec.fit_transform([r['text'] for r in train])
    clf=LogisticRegression(C=4,max_iter=1000,random_state=556).fit(train_matrix,y)
    lex_fit=time.process_time()-c;c=time.process_time()
    lex=clf.decision_function(vec.transform([r['text'] for r in test]))
    lex_cpu=time.process_time()-c
    for r,s in zip(test,lex.tolist()):
        r['lex_scores']=s
        r['native']=rank(r['scores'])[:2]
        r['calibrated']=rank([a+b for a,b in zip(r['scores'],bias)])[:2]
        r['lexical']=rank(s)[:2]
    out={'bias':bias,'rows':rows,'timing':dict(source_cpu=source_cpu,load_cpu=load_cpu,load_wall=load_wall,nli_cpu=nli_cpu,nli_wall=nli_wall,cal_cpu=cal_cpu,lex_fit_cpu=lex_fit,lex_cpu=lex_cpu,total_cpu=time.process_time()-cpu,total_wall=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)}
    output.write_text(json.dumps(out,allow_nan=False,separators=(',',':'))+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('output',type=Path);a=p.parse_args();main(a.root,a.output)
