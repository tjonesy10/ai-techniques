"""X143 reference cache storage with dense reconstruction; no native quant kernel."""
import argparse,hashlib,json,math,os,pathlib,resource,time
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer,DynamicCache
from tools.x141_run import sha,read
from tools.x140_run import SHA

def hashids(tokens):return hashlib.sha256(json.dumps(tokens,separators=(',',':')).encode()).hexdigest()
def verified_model(model):
    manifest=read(pathlib.Path('runs/X106-dev-001/assets.json'))
    for f,item in manifest.items():assert sha(model/f)==item['sha256']
    return manifest['model.safetensors']['sha256']

def prepare(source,prev,model,out):
    start=time.perf_counter();model_sha=verified_model(model);assert sha(source)==SHA
    assert [sha(p) for p in prev[:3]]==['73b019488edb9e2407096a158e29564652b8160f6b296d886213121cc212a31c','03ede04a01db140a45ac59f3c802e2626081540bf168f728894d2cc4a2c60b4c','b193a9f4ec1f59aa591f44e321ec769f3895afe3c0b70a44488df111ba939ddc']
    for p,n in zip(prev[3:],('X140','X141')):assert sha(p)==read(pathlib.Path(f'runs/{n}-heldout-001/summary.json'))['receipt_sha256']
    exclude={r['question_id'] for r in read(prev[0])}
    for p in prev[1:3]:exclude.update(json.loads(x)['qid'] for x in p.read_text().splitlines() if x)
    for p in prev[3:]:exclude.update(r['id'] for r in read(p)['rows'])
    tok=AutoTokenizer.from_pretrained(model,local_files_only=True,trust_remote_code=False)
    enc=lambda s:tok.encode(s,add_special_tokens=False)
    rows=read(source);rows=[r for r in rows if r['question_id'] not in exclude];rows.sort(key=lambda r:hashlib.sha256(('X143:'+r['question_id']).encode()).hexdigest())
    texts=[]
    for r in rows:
        # Flatten only until over 1028 tokens; full prefix eligibility is label-free.
        joined='\n'.join(m['content'] for sess in r['haystack_sessions'] for m in sess)
        ids=enc(joined)
        if len(ids)>=1028:texts.append((r['question_id'],ids[:1028]))
        if len(texts)==6:break
    assert len(texts)==6
    digits={str(i):enc(' '+str(i)) for i in range(10)};assert all(len(x)==1 for x in digits.values()) and len({v[0] for v in digits.values()})==10
    digits={k:v[0] for k,v in digits.items()}
    cases={}
    for length in (128,512,1024):
        a=[]
        for q,ids in texts:a.append(dict(id=q,kind='text',prompt=ids[1024-length:1024],target=ids[1024:1028]))
        for i in range(4):
            seed=hashlib.sha256(f'X143:recall:{length}:{i}'.encode()).hexdigest()
            key='K'+seed[:6];digit=str(int(seed[6:8],16)%10)
            before=enc('Read these records. Answer the question with only one digit.\n')
            fill=enc('\nOther key Z0 has digit 7. Other key Z1 has digit 3. Other key Z2 has digit 5.\n')
            target=enc(f'\nKey {key} has digit {digit}.\n')
            question=enc(f'\nQuestion: What digit belongs to key {key}?\nAnswer:')
            n1=max(0,length//4-len(before));n2=length-len(before)-n1-len(target)-len(question);assert n2>=0
            rep=lambda n:(fill*(n//len(fill)+1))[:n]
            ids=before+rep(n1)+target+rep(n2)+question;assert len(ids)==length
            a.append(dict(id=f'synthetic-{length}-{i}',kind='recall',prompt=ids,target=[digits[digit]],key=key,digit=digit))
        cases[str(length)]=a
    result=dict(model_sha256=model_sha,source_sha256=SHA,previous_receipt_sha256=[sha(p) for p in prev],digits=digits,cases=cases)
    out.mkdir(parents=True,exist_ok=True);(out/'cases.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n')
    (out/'timing.json').write_text(json.dumps(dict(wall_s=time.perf_counter()-start,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))+'\n')

def rss():return int(open('/proc/self/statm').read().split()[1])*os.sysconf('SC_PAGE_SIZE')//1024

def persistent_bytes(cache):
    # Each prefill storage and appended time dimension is contiguous and unique.
    seen=set();total=0
    for layer in cache:
        for entry in layer:
            for t in entry:
                storage=t.untyped_storage();ptr=storage.data_ptr()
                if ptr not in seen:seen.add(ptr);total+=storage.nbytes()
    return total

def compress(x,mode,stats):
    if mode=='fp32':return (x,)
    if mode=='bf16':v=x.to(torch.bfloat16);back=v.float();out=(v,)
    else:
        scale=x.abs().amax(dim=-1,keepdim=True)/127;scale=torch.where(scale>0,scale,torch.ones_like(scale))
        q=torch.round(x/scale).clamp(-127,127).to(torch.int8);back=q.float()*scale;out=(q,scale)
    stats[0]+=float((x-back).square().sum());stats[1]+=float(x.square().sum());stats[2]+=x.numel()
    return out

def restore(entry,mode):
    if mode=='fp32':return entry[0]
    return entry[0].float() if mode=='bf16' else entry[0].float()*entry[1]

def score(model,casespath,mode,length,out):
    started=time.perf_counter();manifest_sha=verified_model(model);case=read(casespath)
    assert case['model_sha256']==manifest_sha and case['source_sha256']==SHA and len(case['cases'][str(length)])==10
    torch.set_num_threads(4);torch.set_num_interop_threads(1)
    load_start=time.perf_counter()
    net=AutoModelForCausalLM.from_pretrained(model,local_files_only=True,trust_remote_code=False,use_safetensors=True,torch_dtype=torch.float32).eval()
    load_s=time.perf_counter()-load_start;load_rss=rss();rows=[]
    with torch.inference_mode():
        for c in case['cases'][str(length)]:
            t=time.perf_counter();ids=c['prompt'];assert len(ids)==length
            # The last prefix token is replayed through the cache-loaded forward.
            pref=net.model(input_ids=torch.tensor([ids[:-1]]),use_cache=True)
            pref_s=time.perf_counter()-t;pref_rss=rss()
            legacy=pref.past_key_values.to_legacy_cache();shape=list(legacy[0][0].shape)
            assert len(legacy)==30 and shape==[1,3,length-1,64]
            stats=[0.,0.,0];t=time.perf_counter()
            stored=tuple(tuple(compress(x,mode,stats) for x in layer) for layer in legacy)
            del legacy,pref
            enc_s=time.perf_counter()-t;stored_rss=rss();bytes_initial=persistent_bytes(stored);decode_s=0.;forward_s=0.;positions=[]
            prev=ids[-1]
            for i,target in enumerate(c['target']):
                t=time.perf_counter()
                loaded=DynamicCache.from_legacy_cache(tuple(tuple(restore(e,mode) for e in layer) for layer in stored))
                decode_s+=time.perf_counter()-t;t=time.perf_counter()
                r=net.model(input_ids=torch.tensor([[prev]]),past_key_values=loaded,use_cache=True)
                logits=net.lm_head(r.last_hidden_state[:,-1,:]).float()[0]
                forward_s+=time.perf_counter()-t
                logp=torch.log_softmax(logits,dim=-1)
                choice=int(logits.argmax());restrict=[] if c['kind']=='text' else [case['digits'][str(k)] for k in range(10)]
                guess=restrict[max(range(len(restrict)),key=lambda k:float(logits[restrict[k]]))] if restrict else choice
                positions.append(dict(target=target,top=choice,choice=guess,target_logp=float(logp[target]),top_logp=float(logp[choice]),digit_logits=[float(logits[j]) for j in restrict],decode_rss_kib=rss()))
                t=time.perf_counter()
                new=r.past_key_values.to_legacy_cache()
                if mode=='fp32':
                    stored=tuple(tuple((x,) for x in layer) for layer in new)
                else:
                    next_cache=[]
                    for oldlayer,newlayer in zip(stored,new):
                        newentries=[]
                        for old,x in zip(oldlayer,newlayer):
                            tail=compress(x[:,:,-1:,:].contiguous(),mode,stats)
                            newentries.append(tuple(torch.cat([o,n],dim=-2) for o,n in zip(old,tail)))
                        next_cache.append(tuple(newentries))
                    stored=tuple(next_cache)
                    del next_cache,newentries,oldlayer,newlayer,old,x,tail
                del loaded,r,new,logits,logp
                enc_s+=time.perf_counter()-t;prev=target
            nbytes=persistent_bytes(stored)
            rows.append(dict(id=c['id'],kind=c['kind'],prompt_sha256=hashids(ids),prefix_length=length,cache_shape=shape,initial_bytes=bytes_initial,final_bytes=nbytes,positions=positions,quantization_stats=stats,prefill_s=pref_s,encode_s=enc_s,restore_s=decode_s,forward_s=forward_s,prefill_rss_kib=pref_rss,stored_rss_kib=stored_rss,after_rss_kib=rss()))
            del stored
    assert verified_model(model)==manifest_sha
    out.mkdir(parents=True,exist_ok=True)
    (out/'receipt.json').write_text(json.dumps(dict(mode=mode,length=length,source_sha256=case['source_sha256'],cases_sha256=sha(casespath),model_sha256=manifest_sha,rows=rows),sort_keys=True,separators=(',',':'))+'\n')
    (out/'timing.json').write_text(json.dumps(dict(wall_s=time.perf_counter()-started,model_load_s=load_s,after_load_rss_kib=load_rss,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='action',required=True)
    a=s.add_parser('prepare')
    for k in ('source','x113','x114','x118','x140','x141','model','out'):a.add_argument(k,type=pathlib.Path)
    a=s.add_parser('score');a.add_argument('model',type=pathlib.Path);a.add_argument('cases',type=pathlib.Path);a.add_argument('mode',choices=['fp32','bf16','int8']);a.add_argument('length',type=int,choices=[128,512,1024]);a.add_argument('out',type=pathlib.Path)
    a=p.parse_args()
    if a.action=='prepare':prepare(a.source,[a.x113,a.x114,a.x118,a.x140,a.x141],a.model,a.out)
    else:score(a.model,a.cases,a.mode,a.length,a.out)
