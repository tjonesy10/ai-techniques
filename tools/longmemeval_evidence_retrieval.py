"""X113: local lexical, dense multi-key, and cascade evidence retrieval."""
import argparse,hashlib,json,math,resource,time,re
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

ROOT=Path(__file__).resolve().parents[1]
SOURCE_HASH='d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442'
TYPES=('knowledge-update','temporal-reasoning','multi-session')
ARMS=('bm25-all','bm25-user','bm25-key','mini-prefix','mini-key','rrf-full','cascade12')

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load_cases(path):
    if path.stat().st_size!=277383467 or sha(path)!=SOURCE_HASH:raise ValueError('source mismatch')
    data=json.loads(path.read_text());assert len(data)==500
    selected=[]
    for t in TYPES:
        v=sorted((x for x in data if x['question_type']==t and not x['question_id'].endswith('_abs')),key=lambda r:(hashlib.sha256(('X113:'+r['question_id']).encode()).digest(),r['question_id']))
        selected.extend(v[:6])
    return selected
def clean(x):return ' '.join(x.split())
def inputs(case):
    ids=case['haystack_session_ids'];sessions=case['haystack_sessions'];dates=case['haystack_dates']
    if not (len(ids)==len(sessions)==len(dates)):raise ValueError('inconsistent occurrences')
    full=[];user=[];keys=[];owner=[];prefix=[];fallback=0
    for i,s in enumerate(sessions):
        allturns=[clean(x['content']) for x in s];uturns=[clean(x['content']) for x in s if x['role']=='user' and x['content'].strip()]
        if not uturns:uturns=allturns;fallback+=1
        full.append(' '.join(allturns));user.append(' '.join(uturns));prefix.append(' '.join(full[-1].split()[:96]))
        cur=[]
        for t in uturns:
            w=t.split();cur.extend(' '.join(w[j:j+96]) for j in range(0,len(w),96))
        if not cur:cur=['']
        keys.extend(cur);owner.extend([i]*len(cur))
    return ids,full,user,keys,owner,prefix,fallback,clean(case['question'])
def words(s):return re.findall(r'[a-z0-9]+',s.lower())
class BM25:
    def __init__(self,docs):
        self.docs=[Counter(words(x)) for x in docs];self.n=len(docs);self.length=np.array([sum(c.values()) for c in self.docs],dtype=np.float64)
        avg=max(self.length.mean(),1e-12);self.norm=1.2*(.25+.75*self.length/avg);p=defaultdict(list)
        for i,c in enumerate(self.docs):
            for w,n in c.items():p[w].append((i,n))
        self.post={w:np.asarray(v,dtype='int32') for w,v in p.items()}
        self.bytes_floor=self.length.nbytes+self.norm.nbytes+sum(len(k.encode())+v.nbytes for k,v in self.post.items())
    def score(self,q):
        out=np.zeros(self.n,dtype=np.float64)
        for w in sorted(set(words(q))):
            if w not in self.post:continue
            p=self.post[w];i,n=p[:,0],p[:,1];idf=math.log1p((self.n-len(i)+.5)/(len(i)+.5))
            out[i]+=idf*n*2.2/(n+self.norm[i])
        return out
class Mini:
    def __init__(self,assets):
        st=time.perf_counter()
        manifest=json.loads((ROOT/'runs/X99-heldout-001/assets.json').read_text())
        for k,v in manifest.items():
            if k.startswith('mini') and ((assets/k).stat().st_size!=v['bytes'] or sha(assets/k)!=v['sha256']):raise ValueError('MiniLM asset mismatch '+k)
        self.tok=Tokenizer.from_file(str(assets/'mini-tokenizer.json'));pad=json.loads((assets/'mini-config.json').read_text())['pad_token_id'];self.tok.enable_padding(direction='right',pad_id=pad,pad_token=self.tok.id_to_token(pad));self.tok.enable_truncation(max_length=128)
        opt=ort.SessionOptions();opt.intra_op_num_threads=4;opt.inter_op_num_threads=1
        self.m=ort.InferenceSession(str(assets/'mini.onnx'),sess_options=opt,providers=['CPUExecutionProvider']);self.s=time.perf_counter()-st;self.model_bytes=(assets/'mini.onnx').stat().st_size
    def encode(self,texts):
        st=time.perf_counter();blocks=[];trunc=tokens=0;attr={'input_ids':'ids','attention_mask':'attention_mask','token_type_ids':'type_ids'}
        for i in range(0,len(texts),16):
            q=self.tok.encode_batch(texts[i:i+16]);trunc+=sum(bool(x.overflowing) for x in q)
            inp={t.name:np.asarray([getattr(x,attr[t.name]) for x in q],dtype=np.int64) for t in self.m.get_inputs()}
            mask=inp['attention_mask'][:,:,None].astype(np.float32);h=self.m.run([self.m.get_outputs()[0].name],inp)[0]
            a=(h*mask).sum(1)/mask.sum(1);a/=np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-12);blocks.append(a.astype(np.float32));tokens+=int(mask.sum())
        z=np.concatenate(blocks);assert np.isfinite(z).all();return z,{'encode_s':time.perf_counter()-st,'truncated':trunc,'tokens':tokens,'keys':len(texts),'vector_bytes':z.nbytes}
def collapse(ids,scores,owner=None):
    result={}
    if owner is None:owner=range(len(ids))
    for i,v in zip(owner,scores,strict=True):
        k=ids[i];result[k]=max(result.get(k,-float('inf')),float(v))
    return result
def rank(scores):return sorted(scores,key=lambda k:(-scores[k],k))
def rrf(a,b):
    assert set(a)==set(b);ra={x:i+1 for i,x in enumerate(a)};rb={x:i+1 for i,x in enumerate(b)}
    return {x:1/(60+ra[x])+1/(60+rb[x]) for x in a}
def metrics(order,gold,k):
    f=[x in gold for x in order[:k]];h=sum(f);dcg=sum(int(flag)/math.log2(i+2) for i,flag in enumerate(f));ideal=sum(1/math.log2(i+2) for i in range(min(k,len(gold))))
    return {'recall':h/len(gold),'ndcg':dcg/ideal,'mrr':next((1/(i+1) for i,flag in enumerate(f) if flag),0.),'hit':int(h>0),'all':int(h==len(gold))}
def retrieve(ids,full,user,keys,owners,prefix,query,model):
    arr={};ranks={};timing={}
    for name,docs,own in [('bm25-all',full,None),('bm25-user',user,None),('bm25-key',keys,owners)]:
        st=time.perf_counter();index=BM25(docs);build=time.perf_counter()-st;st=time.perf_counter();raw=index.score(query);group=collapse(ids,raw,own);ranks[name]=rank(group)
        timing[name]={'build_s':build,'score_rank_s':time.perf_counter()-st,'index_bytes_floor':index.bytes_floor};arr[name]=raw.tolist()
    q,qmeta=model.encode([query]);vec={'query':q}
    for name,docs,own in [('mini-prefix',prefix,None),('mini-key',keys,owners)]:
        z,meta=model.encode(docs);st=time.perf_counter();sc=z@q[0];group=collapse(ids,sc,own);ranks[name]=rank(group);meta['score_rank_s']=time.perf_counter()-st
        vec[name]=z;arr[name]=sc.tolist();timing[name]=meta
    st=time.perf_counter();a=rrf(ranks['bm25-all'],ranks['mini-key']);ranks['rrf-full']=rank(a);timing['rrf-full']={'fuse_s':time.perf_counter()-st};arr['rrf-full']=a
    shortlist=ranks['bm25-all'][:12];short=set(shortlist);indices=[j for j,i in enumerate(owners) if ids[i] in short]
    z,meta=model.encode([keys[j] for j in indices]);st=time.perf_counter();sc=z@q[0];group=collapse(ids,sc,[owners[j] for j in indices]);cas=rrf(shortlist,rank(group));ranks['cascade12']=rank(cas);meta['score_rank_s']=time.perf_counter()-st
    vec['cascade12']=z;arr['cascade12-cos']=sc.tolist();arr['cascade12']=cas;timing['cascade12']=meta
    return ranks,timing,arr,vec,qmeta,indices
def run(source,assets,out,limit):
    st=time.perf_counter();cases=load_cases(source);load_s=time.perf_counter()-st;model=Mini(assets);out.mkdir(exist_ok=True,parents=True);receipt=[];times=[]
    for j,case in enumerate(cases[:limit]):
        s=time.perf_counter();ids,full,user,keys,owners,prefix,fallback,q=inputs(case);prepare=time.perf_counter()-s
        ranks,tim,arr,vec,qmeta,inds=retrieve(ids,full,user,keys,owners,prefix,q,model)
        gold=set(case['answer_session_ids']);assert gold and gold<=set(ids)
        scores={arm:{str(k):metrics(ranks[arm],gold,k) for k in [5,10]} for arm in ARMS}
        rec={'question_id':case['question_id'],'question_type':case['question_type'],'ids':ids,'gold':sorted(gold),'owners':owners,'fallback_sessions':fallback,'cascade_indices':inds,'scores':arr,'ranks':ranks,'metrics':scores}
        receipt.append(rec);times.append({'question_id':case['question_id'],'prepare_s':prepare,'query':qmeta,'arms':tim})
        np.savez_compressed(out/f'vectors-{j:02}.npz',**vec)
        print('completed',j+1,'/',min(limit,len(cases)),len(ids),len(keys),flush=True)
    (out/'receipt.json').write_text(json.dumps(receipt,separators=(',',':')))
    result={'load_s':load_s,'model_setup_s':model.s,'model_bytes':model.model_bytes,'times':times,'elapsed_s':time.perf_counter()-st,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (out/'timing.json').write_text(json.dumps(result,indent=2)+'\n');print('elapsed',result['elapsed_s'],'peak',result['peak_kib'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('assets',type=Path);p.add_argument('out',type=Path);p.add_argument('--limit',type=int,default=18);z=p.parse_args();run(z.source,z.assets,z.out,z.limit)
