"""Independently audit FP32 full-census schedule invariance and compare historical QUINT8."""
import argparse,collections,copy,gzip,json,pathlib,statistics,time
from tokenizers import Tokenizer
from .x197_audit import ROOT,read,sha,reconstruct,check,label,complete

POLICIES=('lexical','global')
def expected_dispatch(lengths,policy):
    original=sorted(lengths);keys=original[:]
    if policy=='global':keys=sorted(original,key=lambda i:(lengths[i],i))
    elif policy=='window64':
        keys=[]
        for i in range(0,len(original),64):keys.extend(sorted(original[i:i+64],key=lambda k:(lengths[k],k)))
    else:assert policy=='lexical'
    return [(ids,[lengths[k] for k in ids],max(lengths[k] for k in ids)) for i in range(0,len(keys),8) for ids in [keys[i:i+8]]]

def validate_dispatch(dispatch,expected,receipt,timing):
    assert len(dispatch)==len(expected)==timing['batches']
    actual=[(d['ids'],d['lengths'],d['pad_to']) for d in dispatch];assert actual==expected
    ids=[k for d in dispatch for k in d['ids']];assert len(ids)==len(set(ids))==len(receipt)==timing['steps']
    assert set(ids)==set(receipt)
    assert sum(len(d['ids'])*d['pad_to'] for d in dispatch)==timing['padded_tokens']
    assert sum(sum(d['lengths']) for d in dispatch)==timing['effective_tokens']
    assert all(n==receipt[k]['effective_tokens'] for d in dispatch for k,n in zip(d['ids'],d['lengths'],strict=True))

def measures(lookup,known,retrieved,truth):
    # Relations counted only for cited/annotated pairs, never assumed for uncited.
    conf=collections.defaultdict(collections.Counter);stats=collections.defaultdict(collections.Counter)
    for q,d in sorted(known):
        ev=truth[q,d];y=label(ev)
        for m in ('empty','top3','full','oracle'):
            if m=='oracle' and not ev:continue
            r=lookup[f'{q}/{-1 if m=="empty" else d}/{m}'];correct=r['stance']==y
            valid=m!='empty' and complete(r,ev);g=r['gate'] is not None
            conf[m][y+'->'+r['stance']]+=1
            stats[m].update(pairs=1,correct=int(correct),positive=int(bool(ev)),complete=int(valid),accepted=int(g),accepted_strict=int(g and correct and valid),accepted_signed=int(g and correct and y!='NEI'))
    evidence=set();signed=set();gated=set();uncited=collections.Counter();retr=collections.Counter()
    for q,d in sorted(retrieved):
        r=lookup[f'{q}/{d}/top3'];retr.update(pairs=1,gated=int(r['gate'] is not None))
        if (q,d) not in known:uncited.update(pairs=1,nonneutral=int(r['stance']!='NEI'),gated=int(r['gate'] is not None));continue
        ev=truth[q,d]
        if complete(r,ev):
            evidence.add(q)
            if r['stance']==label(ev):
                signed.add(q)
                if r['gate'] is not None:gated.add(q)
    return {'modes':{k:{**v,'accuracy':v['correct']/v['pairs'],'strict_precision':v['accepted_strict']/v['accepted'] if v['accepted'] else None,'confusion':dict(conf[k])} for k,v in stats.items()},'retrieval':{**retr,'evidence_complete_untruncated':len(evidence),'correct_stance_complete_claims':len(signed),'gated_complete_claims':len(gated),'uncited':dict(uncited)}}

def delta(base,other):
    assert set(base)==set(other)
    vals=[abs(x-y) for k in base for x,y in zip(base[k]['logits'],other[k]['logits'],strict=True)]
    return dict(max_abs_logit=max(vals),median_abs_logit=statistics.median(vals),changed_logits=sum(a['logits']!=other[k]['logits'] for k,a in base.items()),argmax_flips=sum(a['stance']!=other[k]['stance'] for k,a in base.items()),gate_flips=sum(a['gate']!=other[k]['gate'] for k,a in base.items()),decision_flips=sum((a['stance'],a['gate'])!=(other[k]['stance'],other[k]['gate']) for k,a in base.items()))

def main():
    p=argparse.ArgumentParser()
    for n in ('source','model','fp32_model','retrieval','parent','quant_runs','runs','output'):p.add_argument(n,type=pathlib.Path)
    a=p.parse_args();start=time.perf_counter();pin=json.loads((ROOT/'runs/X205-heldout-001/source-manifest.json').read_text())
    for base,hs in ((a.source,pin['data_hashes']),(a.model,pin['model_hashes'])):
        for f,h in hs.items():assert sha((base/f).read_bytes())==h
    assert sha(a.fp32_model.read_bytes())==pin['fp32_sha256']
    rr=gzip.decompress((a.retrieval/'receipts.json.gz').read_bytes());par=gzip.decompress((a.parent/'receipts.json.gz').read_bytes())
    assert sha(rr)==pin['x196_receipt_sha256'] and sha(par)==pin['x197_receipt_sha256']
    claims=read(a.source/'data/claims_dev.jsonl');corpus={r['doc_id']:r for r in read(a.source/'data/corpus.jsonl')}
    jobs,known,retrieved,truth,oracle=reconstruct(claims,corpus,json.loads(rr));keys={f'{q}/{d}/{m}':(q,d,m) for q,d,m in jobs}
    tok=Tokenizer.from_file(str(a.model/'tokenizer.json'));tok.no_padding();tok.enable_truncation(max_length=256,strategy='only_first');full=Tokenizer.from_file(str(a.model/'tokenizer.json'));full.no_padding();full.no_truncation()
    parent={r['id']:r for r in json.loads(par)};assert set(keys)==set(parent) and len(keys)==1873
    lengths={}
    for ident,key in keys.items():
        check(parent[ident],key,jobs[key],full,tok);lengths[ident]=len(tok.encode(*jobs[key][:2]).ids)
    outputs={};timings={};quality={};controls=0;replays={}
    for policy in POLICIES:
        expected=expected_dispatch(lengths,policy);raws=[];ds=[];ts=[]
        for rep in (1,2):
            d=a.runs/f'{policy}-{rep}';raw=gzip.decompress((d/'receipts.json.gz').read_bytes());dr=gzip.decompress((d/'dispatch.json.gz').read_bytes());t=json.loads((d/'timing.json').read_text());ts.append(t)
            assert t['policy']==policy and t['precision']=='fp32' and t['model_sha256']==pin['fp32_sha256'] and sha(raw)==t['receipt_sha256'] and sha(dr)==t['dispatch_sha256'];rows=json.loads(raw);dispatch=json.loads(dr);lookup={r['id']:r for r in rows}
            assert [r['id'] for r in rows]==sorted(keys) and set(lookup)==set(keys)
            for ident,key in keys.items():check(lookup[ident],key,jobs[key],full,tok)
            validate_dispatch(dispatch,expected,lookup,t);raws.append(raw);ds.append(dr)
            if controls==0:
                cases=[]
                z=copy.deepcopy(dispatch);z[0]['ids'][0],z[0]['ids'][1]=z[0]['ids'][1],z[0]['ids'][0];cases.append((z,lookup,t))
                z=copy.deepcopy(dispatch);z[0]['ids'][1]=z[0]['ids'][0];cases.append((z,lookup,t))
                z=copy.deepcopy(dispatch);z[0]['lengths'][0]+=1;cases.append((z,lookup,t))
                z=copy.deepcopy(dispatch);z[0]['pad_to']+=1;cases.append((z,lookup,t))
                for dc,rc,tc in cases:
                    try:validate_dispatch(dc,expected,rc,tc)
                    except AssertionError:controls+=1
                    else:raise AssertionError('corrupted dispatch accepted')
                ident=rows[0]['id'];key=keys[ident]
                for field,val in [('gate','INVALID'),('token_sha256','0'*64)]:
                    bad=copy.deepcopy(lookup[ident]);bad[field]=val
                    try:check(bad,key,jobs[key],full,tok)
                    except AssertionError:controls+=1
                    else:raise AssertionError('corrupted model receipt accepted')
        replays[policy]=dict(receipt_exact=raws[0]==raws[1],dispatch_exact=ds[0]==ds[1],decision_repeat=delta({r['id']:r for r in json.loads(raws[0])},{r['id']:r for r in json.loads(raws[1])}))
        outputs[policy]={r['id']:r for r in json.loads(raws[0])};timings[policy]=ts
        quality[policy]=[measures({r['id']:r for r in json.loads(raw)},known,retrieved,truth) for raw in raws]
    assert controls==6

    # Compare each repeat, not merely first-pass aggregates.
    pair_deltas=[]
    for rep in (1,2):
        def get(policy):
            raw=gzip.decompress((a.runs/f'{policy}-{rep}'/'receipts.json.gz').read_bytes())
            return {r['id']:r for r in json.loads(raw)}
        pair_deltas.append(delta(get('lexical'),get('global')))
    stable=lambda d:d['max_abs_logit']<=1e-4 and d['decision_flips']==0
    gates=dict(transparent=all(stable(d) for d in pair_deltas) and all(stable(v['decision_repeat']) for v in replays.values()),padding=all(x['padded_tokens']<=.75*y['padded_tokens'] for x,y in zip(timings['global'],timings['lexical'])),wall=all(x['total_s']<=.8*y['total_s'] for x,y in zip(timings['global'],timings['lexical'])),quality=all(x['modes']['top3']['correct']==y['modes']['top3']['correct'] and x['modes']['top3']['accepted']==y['modes']['top3']['accepted'] and x['modes']['top3']['accepted_strict']==y['modes']['top3']['accepted_strict'] for x,y in zip(quality['global'],quality['lexical'])),audit=True)
    historical={}
    for pol in POLICIES:
        d=a.quant_runs/f'{pol}-1';raw=gzip.decompress((d/'receipts.json.gz').read_bytes());dr=gzip.decompress((d/'dispatch.json.gz').read_bytes());t=json.loads((d/'timing.json').read_text());assert sha(raw)==pin['historical_quant_receipts'][pol]==t['receipt_sha256'] and sha(dr)==t['dispatch_sha256']
        lookup={r['id']:r for r in json.loads(raw)};assert set(lookup)==set(keys)
        for ident,key in keys.items():check(lookup[ident],key,jobs[key],full,tok)
        validate_dispatch(json.loads(dr),expected_dispatch(lengths,pol),lookup,t)
        historical[pol]=dict(timing=t,quality=measures(lookup,known,retrieved,truth),fp32_delta=delta(lookup,outputs[pol]))
    result=dict(policies=timings,quality=quality,deltas=pair_deltas,replays=replays,gates=gates,historical_quant=historical,controls=controls,source_pairs=len(keys),verified_fp32_receipts=len(keys)*4,verified_historical_receipts=len(keys)*2,verified_fp32_batches=sum(r['batches'] for v in timings.values() for r in v),verified_historical_batches=sum(x['timing']['batches'] for x in historical.values()),audit_s=time.perf_counter()-start)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:result[k] for k in ('gates','deltas','replays','verified_fp32_receipts','audit_s')},indent=2))
if __name__=='__main__':main()
