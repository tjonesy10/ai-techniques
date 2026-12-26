"""Independent risk-ranking and source outcome audit on every cascade decision."""
import argparse,collections,copy,gzip,hashlib,json,math,pathlib,statistics,time
from tokenizers import Tokenizer
from tools.x197_audit import ROOT,read,sha,reconstruct,check
from tools.x198_audit import measures
from tools.x197_run import blob

def choice_order(q,policy):
    ranks=[]
    for k,r in q.items():
        if policy.startswith('random'):
            val=hashlib.sha256(('X207/random/'+policy.removeprefix('random')+'/'+k).encode()).hexdigest()
        else:
            ordered=sorted(r['logits']);m=ordered[-1]-ordered[-2];p=r['probability']
            g=abs(math.log(p/(1-p))-math.log(9)) if r['stance']!='NEI' and p<1 else float('inf')
            val={'margin':m,'gate':g,'combined':min(m,g)/2}[policy]
        ranks.append((val,k))
    return [k for _,k in sorted(ranks)]

def validate(case,policy,budget,q,f):
    n=len(q)
    count=n if policy=='all_fp32' else 0 if policy=='all_quant' else math.ceil(n*budget/100)
    picked=set(q) if policy=='all_fp32' else set() if policy=='all_quant' else set(choice_order(q,policy)[:count])
    assert case['policy']==policy and case['budget']==budget and case['fp32_count']==count
    assert len(case['rows'])==n and [r[0] for r in case['rows']]==sorted(q)
    lookup={}
    for k,sel,stance,gate,digest in case['rows']:
        assert type(sel) is bool and sel==(k in picked)
        source=f[k] if sel else q[k];assert [stance,gate,digest]==[source['stance'],source['gate'],sha(blob(source['logits']))]
        lookup[k]=source
    ls=sorted((q[k]['effective_tokens'],k) for k in picked)
    assert case['fp32_effective']==sum(v for v,_ in ls) and case['fp32_padded']==sum(len(b)*b[-1][0] for i in range(0,len(ls),8) for b in [ls[i:i+8]])
    return lookup

def main():
    p=argparse.ArgumentParser()
    for k in ('source','model','retrieval','quant_runs','fp32_runs','first','repeat','output'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();start=time.perf_counter();pin=json.loads((ROOT/'runs/X207-heldout-001/source-manifest.json').read_text())
    for d,hs in ((a.source,pin['data_hashes']),(a.model,pin['model_hashes'])):
        for fn,h in hs.items():assert sha((d/fn).read_bytes())==h
    raw=(a.fp32_runs/'audit.json').read_bytes();assert sha(raw)==pin['x205_audit_sha256'] and json.loads(raw)['gates']['transparent']
    rr=gzip.decompress((a.retrieval/'receipts.json.gz').read_bytes());assert sha(rr)==pin['x196_receipt_sha256']
    jobs,known,retrieved,truth,_=reconstruct(read(a.source/'data/claims_dev.jsonl'),{r['doc_id']:r for r in read(a.source/'data/corpus.jsonl')},json.loads(rr));keys={f'{q}/{d}/{m}':(q,d,m) for q,d,m in jobs}
    tok=Tokenizer.from_file(str(a.model/'tokenizer.json'));tok.no_padding();tok.enable_truncation(max_length=256,strategy='only_first');full=Tokenizer.from_file(str(a.model/'tokenizer.json'));full.no_padding();full.no_truncation()
    vals=[]
    for d,name in ((a.quant_runs,'quant'),(a.fp32_runs,'fp32')):
        raw=gzip.decompress((d/'global-1/receipts.json.gz').read_bytes());assert sha(raw)==pin[name+'_receipt_sha256']
        val={r['id']:r for r in json.loads(raw)};assert set(val)==set(keys) and len(val)==1873
        for k,key in keys.items():check(val[k],key,jobs[key],full,tok)
        vals.append(val)
    q,f=vals
    seq=[('all_quant',0),('all_fp32',len(q))]+[(p,b) for p in ['margin','gate','combined',*(f'random{i}' for i in range(8))] for b in (10,25,50,75)]
    outputs=[];raws=[];ctrl=0
    target=lambda r:(r['stance'],r['gate'])
    orig=sum(target(q[k])!=target(f[k]) for k in q)
    for directory in (a.first,a.repeat):
        raw=gzip.decompress((directory/'receipts.json.gz').read_bytes());t=json.loads((directory/'timing.json').read_text());assert sha(raw)==t['sha256'];raws.append(raw)
        cases=json.loads(raw);assert len(cases)==len(seq)==46
        result={}
        for case,(p,b) in zip(cases,seq,strict=True):
            lookup=validate(case,p,b,q,f)
            disagreement=sum(target(lookup[k])!=target(f[k]) for k in q)
            result[f'{p}/{b}']=dict(fp32_count=case['fp32_count'],fp32_effective=case['fp32_effective'],fp32_padded=case['fp32_padded'],disagreement=disagreement,recovery=(orig-disagreement)/orig if orig else None,quality=measures(lookup,known,retrieved,truth))
            if ctrl==0:
                for i in range(6):
                    bad=copy.deepcopy(case)
                    if i==0:bad['budget']+=1
                    elif i==1:bad['fp32_count']+=1
                    elif i==2:bad['rows'][0][1]=not bad['rows'][0][1]
                    elif i==3:bad['rows'][0][2]='bad'
                    elif i==4:bad['rows'][0][4]='0'*64
                    elif i==5:bad['fp32_padded']+=1
                    try:validate(bad,p,b,q,f)
                    except AssertionError:ctrl+=1
                    else:raise AssertionError('corruption accepted')
        outputs.append(result)
    assert ctrl==6 and outputs[0]==outputs[1] and raws[0]==raws[1]
    o=outputs[0];candidate=o['combined/25'];random=statistics.mean(o[f'random{i}/25']['recovery'] for i in range(8)) if orig else None
    baseline=[o[k]['quality']['modes']['top3'] for k in ('all_quant/0',f'all_fp32/{len(q)}')]
    v=candidate['quality']['modes']['top3']
    gates=dict(recover=bool(orig and candidate['recovery']>=.60),random=bool(orig and candidate['recovery']>=random+.10),stance=v['accuracy']>=max(x['accuracy'] for x in baseline)-.02,strict=v['accepted_strict']>=min(x['accepted_strict'] for x in baseline),audit=True)
    result=dict(gates=gates,original_disagreements=orig,random_recovery_25=random,primary=candidate,all_cases=o,source_pairs=len(q),verified_candidate_receipts=len(q)*len(seq)*2,verified_parent_receipts=len(q)*2,controls=ctrl,repeat_exact=True,audit_s=time.perf_counter()-start,modeled_dual_weight_bytes=pin['model_hashes_bytes']+pin['fp32_bytes'])
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:result[k] for k in ('gates','original_disagreements','random_recovery_25','primary','verified_candidate_receipts','audit_s')},indent=2))
if __name__=='__main__':main()
