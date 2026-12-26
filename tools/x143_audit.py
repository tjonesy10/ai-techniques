"""Independent source and receipt arithmetic for X143."""
import argparse,copy,hashlib,json,math,statistics
from pathlib import Path
from transformers import AutoTokenizer

def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def h(t):return hashlib.sha256(t.encode()).hexdigest()
def tokenhash(t):return h(json.dumps(t,separators=(',',':')))

def audit_cases(a):
    bundle=read(a.cases)
    assert sha(a.source)=='d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442'==bundle['source_sha256']
    prev=[a.x113,a.x114,a.x118,a.x140,a.x141]
    assert [sha(p) for p in prev]==bundle['previous_receipt_sha256']
    assert bundle['previous_receipt_sha256'][:3]==['73b019488edb9e2407096a158e29564652b8160f6b296d886213121cc212a31c','03ede04a01db140a45ac59f3c802e2626081540bf168f728894d2cc4a2c60b4c','b193a9f4ec1f59aa591f44e321ec769f3895afe3c0b70a44488df111ba939ddc']
    for p,n in zip(prev[3:],('X140','X141')):assert sha(p)==read(Path(f'runs/{n}-heldout-001/summary.json'))['receipt_sha256']
    manifest=read(Path('runs/X106-dev-001/assets.json'))
    for k,v in manifest.items():assert sha(a.model/k)==v['sha256']
    assert bundle['model_sha256']==manifest['model.safetensors']['sha256']
    tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True,trust_remote_code=False)
    enc=lambda s:tok.encode(s,add_special_tokens=False)
    excl={x['question_id'] for x in read(prev[0])}
    for p in prev[1:3]:excl|={json.loads(line)['qid'] for line in p.read_text().splitlines() if line}
    for p in prev[3:]:excl|={x['id'] for x in read(p)['rows']}
    lookup={r['question_id']:r for r in read(a.source) if r['question_id'] not in excl}
    selected={}
    for i in sorted(lookup,key=lambda x:h('X143:'+x)):
        words=[m['content'] for s in lookup[i]['haystack_sessions'] for m in s]
        ids=enc('\n'.join(words))
        if len(ids)>=1028:selected[i]=ids[:1028]
        if len(selected)==6:break
    assert len(selected)==6
    digits={str(i):enc(' '+str(i))[0] for i in range(10)}
    assert bundle['digits']==digits
    for length in (128,512,1024):
        c=bundle['cases'][str(length)]
        assert [r['id'] for r in c[:6]]==list(selected)
        for r in c[:6]:
            x=selected[r['id']];assert r['kind']=='text' and r['prompt']==x[1024-length:1024] and r['target']==x[1024:1028]
        for i,r in enumerate(c[6:]):
            seed=h(f'X143:recall:{length}:{i}');key='K'+seed[:6];digit=str(int(seed[6:8],16)%10)
            assert r['id']==f'synthetic-{length}-{i}' and r['kind']=='recall' and r['key']==key and r['digit']==digit and r['target']==[digits[digit]]
            assert len(r['prompt'])==length
            decoded=tok.decode(r['prompt']);assert decoded.count(f'Key {key} has digit {digit}.')==1 and decoded.count(f'key {key}?')==1
            assert decoded.count(key)==2 and decoded.endswith('Answer:')
            pos=next(j for j in range(len(r['prompt'])) if key in tok.decode(r['prompt'][max(0,j-10):j+1]))
            assert abs(pos-length//4)<15
    return bundle

def audit_receipt(receipt,bundle,length,mode,cases_sha):
    assert receipt['mode']==mode and receipt['length']==length and receipt['cases_sha256']==cases_sha and receipt['source_sha256']==bundle['source_sha256'] and receipt['model_sha256']==bundle['model_sha256']
    rows=receipt['rows'];cases=bundle['cases'][str(length)];assert len(rows)==len(cases)==10
    payload_per_token=2*30*3*(64*(4 if mode=='fp32' else 2 if mode=='bf16' else 1)+(4 if mode=='int8' else 0))
    for r,c in zip(rows,cases):
        assert r['id']==c['id'] and r['kind']==c['kind'] and r['prompt_sha256']==tokenhash(c['prompt']) and r['prefix_length']==length
        n=len(c['target']);assert r['cache_shape']==[1,3,length-1,64]
        assert r['initial_bytes']==payload_per_token*(length-1) and r['final_bytes']==payload_per_token*(length-1+n)
        error,norm,elems=r['quantization_stats'];assert math.isfinite(error) and math.isfinite(norm) and error>=0 and norm>=0
        assert elems==(0 if mode=='fp32' else 2*30*3*64*(length-1+n))
        for k in ('prefill_s','encode_s','restore_s','forward_s','prefill_rss_kib','stored_rss_kib','after_rss_kib'): assert math.isfinite(r[k]) and r[k]>=0
        assert len(r['positions'])==n
        for j,(p,t) in enumerate(zip(r['positions'],c['target'])):
            assert p['target']==t and 0<=p['top']<49152 and 0<=p['choice']<49152
            assert math.isfinite(p['target_logp']) and math.isfinite(p['top_logp']) and p['target_logp']<=p['top_logp']+1e-6 and p['top_logp']<=0 and p['decode_rss_kib']>0
            if c['kind']=='text':assert p['choice']==p['top'] and not p['digit_logits']
            else:
                vals=p['digit_logits'];assert len(vals)==10 and all(math.isfinite(x) for x in vals)
                assert p['choice']==bundle['digits'][str(vals.index(max(vals)))]

def main(a):
    bundle=audit_cases(a);casehash=sha(a.cases)
    metrics={};all_receipts={}
    for mode in ('fp32','bf16','int8'):
        rows=[];timings=[]
        for l in (128,512,1024):
            dir=a.inference/f'{mode}-{l}';r=read(dir/'receipt.json');audit_receipt(r,bundle,l,mode,casehash);all_receipts[mode,l]=r
            rows+=r['rows'];t=read(dir/'timing.json');assert t['peak_kib']>=t['after_load_rss_kib']>0 and t['wall_s']>=t['model_load_s']>0;timings.append(t)
        pp=[p for r in rows if r['kind']=='text' for p in r['positions']]
        rr=[p for r in rows if r['kind']=='recall' for p in r['positions']]
        nll=-sum(p['target_logp'] for p in pp)/len(pp)
        m=dict(text_tokens=len(pp),nll=nll,ppl=math.exp(nll),exact_digit=sum(p['choice']==p['target'] for p in rr),digit_cases=len(rr),max_peak_kib=max(t['peak_kib'] for t in timings),median_stored_rss_kib=statistics.median(r['stored_rss_kib'] for r in rows),wall_s=sum(t['wall_s'] for t in timings),retained_bytes_by_length={str(l):all_receipts[mode,l]['rows'][0]['initial_bytes'] for l in (128,512,1024)},prefill_s=sum(r['prefill_s'] for r in rows),cache_encode_s=sum(r['encode_s'] for r in rows),cache_restore_s=sum(r['restore_s'] for r in rows),forward_s=sum(r['forward_s'] for r in rows))
        metrics[mode]=m
        if mode!='fp32':
            base=[p for l in (128,512,1024) for r in all_receipts['fp32',l]['rows'] if r['kind']=='text' for p in r['positions']]
            m['top1_agreement']=sum(x['top']==y['top'] for x,y in zip(pp,base))/len(pp)
            b=metrics['fp32'];m['gates']=dict(payload=all(m['retained_bytes_by_length'][k]<=.6*v for k,v in b['retained_bytes_by_length'].items()),ppl=m['ppl']<=1.05*b['ppl'],top1=m['top1_agreement']>=.95,recall=(m['exact_digit']>=b['exact_digit']-1) if b['exact_digit']>=6 else None,rss=m['median_stored_rss_kib']<=.9*b['median_stored_rss_kib'] and m['max_peak_kib']<=b['max_peak_kib'],wall=m['wall_s']<=1.5*b['wall_s'])
    original=all_receipts['int8',128]
    for fn in [lambda r:r.update(mode='fp32'),lambda r:r['rows'][0].update(id='bad'),lambda r:r['rows'][0].update(initial_bytes=-1),lambda r:r['rows'][0]['positions'][0].update(target=-1),lambda r:r['rows'][0]['positions'][0].update(target_logp=1.),lambda r:r['rows'][-1]['positions'][0].update(digit_logits=[])]:
        bad=copy.deepcopy(original);fn(bad)
        try:audit_receipt(bad,bundle,128,'int8',casehash)
        except (AssertionError,IndexError,KeyError):continue
        raise AssertionError('corrupt receipt accepted')
    print(json.dumps(dict(metrics=metrics,corruptions_rejected=6,cases_sha256=casehash,nine_receipts={f'{m}-{l}':sha(a.inference/f'{m}-{l}'/'receipt.json') for m,l in all_receipts}),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('source','x113','x114','x118','x140','x141','model','cases','inference'):p.add_argument(k,type=Path)
    main(p.parse_args())
