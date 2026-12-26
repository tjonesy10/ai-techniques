"""X126 separate offline CPU workers for matched FP32 / QUINT8 NLI."""
import argparse,hashlib,json,math,resource,time
from collections import Counter
from pathlib import Path
import contrastive_source_revision as base

HASHES={
'config.json':'8e5e5a78c49ae3de93ba511c07fe76b895e148b486829429b2027d11e97be1f1',
'tokenizer.json':'ff6f6cebf55bcccc4a80b52e956f16ae9d11b0bad02c7db4e7b36975488bf840',
'tokenizer_config.json':'4a12c6f429c27b63f45d4df052c9fd5a0cae0a7ddb42879f3f97bd2137bb9da9',
'special_tokens_map.json':'66715ae6a0dd4aff4fe228bcaaccac6e52c83fd0ba80992c2be7d0e43b362307',
'vocab.json':'ed19656ea1707df69134c4af35c8ceda2cc9860bf2c3495026153a133670ab5e',
'merges.txt':'1ce1664773c50f3e0cc8842619a93edc4624525b728b188a9e0be33b7726adc5',
'onnx/model.onnx':'807d33fffefd95ad60e2a91f54eed50a92aa53c077945a6842bb587a49a3fdf3',
'onnx/model_quint8_avx2.onnx':'44391a5241a62e0083c1a8899a71e69a092b95aea5ba89e14062925468eceac7'}
MODEL={'fp32':'onnx/model.onnx','int8':'onnx/model_quint8_avx2.onnx'}
OLD_HASH='2886d4ed53ec117ff13b657b2776eb4c04abf892d9ea752386fe3efffcf36f59'
def byteshash(b):return hashlib.sha256(b).hexdigest()
def tokenhash(ids):return byteshash(json.dumps(ids,separators=(',',':')).encode())
def write(p,r):p.write_text(json.dumps(r,separators=(',',':'))+'\n')
def inventory(data):
    dev,_=base.groups(data,'dev');test,_=base.groups(data,'test')
    pages={p[0]['page'] for p in dev};cases={p[0]['case_id'] for p in dev};claims={p[0]['claim'] for p in dev}
    ev={r['evidence'] for p in dev for r in p};uid={r['unique_id'] for p in dev for r in p}
    train=[p for p in dev if int(base.h(p[0]['page']),16)%5!=0]
    cal=[p for p in dev if int(base.h(p[0]['page']),16)%5==0]
    test=[p for p in test if p[0]['page'] not in pages and p[0]['case_id'] not in cases and p[0]['claim'] not in claims and all(r['evidence'] not in ev and r['unique_id'] not in uid for r in p)]
    return train,cal,test
def prepare(data,old,out):
    st=time.perf_counter();blob=old.read_bytes();assert byteshash(blob)==OLD_HASH;olddata=json.loads(blob)
    train,cal,test=inventory(data);oldgroups={'train':train[:2000],'cal':cal[:500],'test':test[:1000]}
    for k,v in oldgroups.items():assert [base.pid(x) for x in v]==[r['id'] for r in olddata['rows'][k]]
    prev=[p for vals in oldgroups.values() for p in vals]
    pages={p[0]['page'] for p in prev};claims={p[0]['claim'] for p in prev};ev={r['evidence'] for p in prev for r in p};uid={r['unique_id'] for p in prev for r in p}
    selected={};over={}
    for name,pairs,limit in [('cal',cal,200),('test',test,400)]:
        seen=Counter();keep=[]
        for p in pairs:
            checks={'page':p[0]['page'] in pages,'claim':p[0]['claim'] in claims,'evidence':any(r['evidence'] in ev for r in p),'uid':any(r['unique_id'] in uid for r in p)}
            for k,v in checks.items():seen[k]+=v
            if not any(checks.values()):keep.append(p)
        over[name]=dict(seen)|{'available':len(keep),'before':len(pairs)}
        selected[name]=keep[:limit]
    cheap={k:base.predict(base.matrix(v),olddata['model']) for k,v in selected.items()}
    out.mkdir(parents=True,exist_ok=True);write(out/'prepared.json',{'groups':selected,'overlap':over,'cheap':cheap})
    write(out/'prepare_timing.json',{'seconds':time.perf_counter()-st,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
    print('new groups',{k:len(v) for k,v in selected.items()},flush=True)
def worker(assets,prepared,arm,out):
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer
    start=time.perf_counter();t=time.perf_counter()
    for f,h in HASHES.items():
        if f.startswith('onnx/') and f!=MODEL[arm]:continue
        assert byteshash((assets/f).read_bytes())==h
    pin_s=time.perf_counter()-t
    assert json.loads((assets/'config.json').read_text())['id2label']=={'0':'contradiction','1':'entailment','2':'neutral'}
    t=time.perf_counter();tok=Tokenizer.from_file(str(assets/'tokenizer.json'));tok.no_padding();tok.no_truncation()
    sesopt=ort.SessionOptions();sesopt.intra_op_num_threads=2;sesopt.inter_op_num_threads=1;sesopt.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
    session=ort.InferenceSession(str(assets/MODEL[arm]),sess_options=sesopt,providers=['CPUExecutionProvider'])
    names=[x.name for x in session.get_inputs()];load_s=time.perf_counter()-t
    data=json.loads(prepared.read_text());inputs=[]
    for cohort in ('cal','test'):
        for p in data['groups'][cohort]:
            for j,r in enumerate(p):inputs.append((cohort,base.pid(p),j,r['evidence'],r['claim']))
    token_s=forward_s=0.;results=[]
    for i in range(0,len(inputs),8):
        batch=inputs[i:i+8];pairs=[(r[3],r[4]) for r in batch]
        t=time.perf_counter();tok.no_truncation();tok.no_padding();orig=tok.encode_batch(pairs)
        lengths=[len(e.ids) for e in orig]
        assert tok.token_to_id('<pad>')==1
        tok.enable_truncation(max_length=256,strategy='longest_first');tok.enable_padding(pad_id=1,pad_token='<pad>')
        enc=tok.encode_batch(pairs)
        feed={n:np.asarray([{'input_ids':e.ids,'attention_mask':e.attention_mask,'token_type_ids':e.type_ids}[n] for e in enc],dtype=np.int64) for n in names}
        token_s+=time.perf_counter()-t
        t=time.perf_counter();logits=session.run(None,feed)[0];forward_s+=time.perf_counter()-t
        assert logits.shape==(len(batch),3) and np.isfinite(logits).all()
        for row,e,n,l in zip(batch,enc,lengths,logits):
            real=[v for v,m in zip(e.ids,e.attention_mask) if m];results.append([row[0],row[1],row[2],n,len(real),len(e.ids),tokenhash(real),[float(x) for x in l]])
    out.mkdir(parents=True,exist_ok=True);write(out/(arm+'.json'),{'arm':arm,'model_sha256':HASHES[MODEL[arm]],'model_bytes':(assets/MODEL[arm]).stat().st_size,'input_names':names,'rows':results})
    write(out/(arm+'-timing.json'),{'pin_s':pin_s,'load_s':load_s,'token_s':token_s,'forward_s':forward_s,'scoring_s':token_s+forward_s,'seconds':time.perf_counter()-start,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
    print(arm,'scored',len(results),flush=True)
def sigmoid(x):return 1/(1+math.exp(-min(700,abs(x))))
def softmax(v):
    e=[math.exp(x-max(v)) for x in v];return [x/sum(e) for x in e]
def pair_decisions(prep,results):
    groups={k:{base.pid(p):p for p in v} for k,v in prep['groups'].items()};out={k:[] for k in ('cal','test')}
    for i in range(0,len(results),2):
        a,b=results[i:i+2];assert a[:2]==b[:2] and [a[2],b[2]]==[0,1]
        cohort,pid=a[:2];p=groups[cohort][pid];y=int(p[0]['label']=='SUPPORTS')
        l,m=a[-1],b[-1];rank=l[1]-l[0]-(m[1]-m[0]);la=max(range(3),key=lambda j:l[j]);lb=max(range(3),key=lambda j:m[j])
        comp=[la,lb] in ([1,0],[0,1]) and (rank>0)==(la==1) and rank!=0
        probs=[softmax(l)[la],softmax(m)[lb]]
        out[cohort].append({'id':pid,'label':y,'rank':rank,'reverse':-rank,'rank_conf':sigmoid(rank),'comp':comp,'comp_conf':min(probs),'labels':[la,lb]})
    return out
def eligible(r,mode,t):
    return r['rank']!=0 and (mode!='comp' or r['comp']) and r[mode+'_conf']>=t
def metric(rows,mode,t=None):
    if t is None:chosen=rows
    else:chosen=[r for r in rows if eligible(r,mode,t)]
    return {'accepted':len(chosen),'correct':sum(r['rank']!=0 and (r['rank']>0)==bool(r['label']) and (r['reverse']>0)!=bool(r['label']) for r in chosen)}
def gate(rows,mode):
    candidates=[]
    for t in base.THRESHOLDS:
        m=metric(rows,mode,t)
        if m['correct']>=50 and m['correct']/m['accepted']>=.95:candidates.append((m['accepted'],-t))
    return -max(candidates)[1] if candidates else None
def score(prepared,out):
    p=json.loads(prepared.read_text());result={}
    for arm in ('fp32','int8'):
        raw=json.loads((out/(arm+'.json')).read_text());dec=pair_decisions(p,raw['rows'])
        thresholds={k:gate(dec['cal'],k) for k in ('rank','comp')}
        result[arm]={'decisions':dec,'thresholds':thresholds,'gated':{k:metric(dec['test'],k,t) if t is not None else {'accepted':0,'correct':0} for k,t in thresholds.items()}}
    for arm in ('lexical','individual','pair'):
        dec={k:[{'id':r['id'],'label':r['label'],'rank':r['logits'][arm],'reverse':r['reverse'][arm],'rank_conf':sigmoid(r['logits'][arm])} for r in rows] for k,rows in p['cheap'].items()}
        threshold=None if arm=='lexical' else gate(dec['cal'],'rank')
        result[arm]={'decisions':dec,'thresholds':{'rank':threshold},'gated':{'rank':metric(dec['test'],'rank',threshold) if threshold is not None else {'accepted':0,'correct':0}}}
    write(out/'scores.json',result)
if __name__=='__main__':
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest='cmd',required=True)
    p=sub.add_parser('prepare');p.add_argument('data',type=Path);p.add_argument('old',type=Path);p.add_argument('out',type=Path)
    p=sub.add_parser('worker');p.add_argument('assets',type=Path);p.add_argument('prepared',type=Path);p.add_argument('arm',choices=MODEL);p.add_argument('out',type=Path)
    p=sub.add_parser('score');p.add_argument('prepared',type=Path);p.add_argument('out',type=Path)
    z=a.parse_args()
    if z.cmd=='prepare':prepare(z.data,z.old,z.out)
    elif z.cmd=='worker':worker(z.assets,z.prepared,z.arm,z.out)
    else:score(z.prepared,z.out)
