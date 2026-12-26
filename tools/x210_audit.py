"""Read exact source-bound inference receipts, independently reconstruct, compare both repeats."""
import argparse,copy,gzip,json,pathlib,time
from tokenizers import Tokenizer
from .x197_audit import ROOT,read,sha,reconstruct,check
from .x205_audit import expected_dispatch,validate_dispatch,measures,delta

ARMS=('fp32-global','w4-lexical','w4-global')
def invariant(d):
    return d['max_abs_logit']<=1e-4 and d['decision_flips']==0

def gates(out,timing,quality,compares,controls):
    same=[delta(out[a,1],out[a,2]) for a in ARMS]
    same += [delta(out['w4-lexical',i],out['w4-global',j]) for i in (1,2) for j in (1,2)]
    def quality_ok(i):
        f=quality['fp32-global',i];w=quality['w4-global',i]
        a=f['modes']['top3'];b=w['modes']['top3']
        return (compares[i-1]['decision_flips']<=.10*1873 and
                b['accuracy']>=a['accuracy']-.02 and b['accepted_strict']>=a['accepted_strict'] and
                w['retrieval']['gated_complete_claims']>=f['retrieval']['gated_complete_claims'])
    g=dict(invariance=all(invariant(d) for d in same),
        scheduling=all(timing['w4-global',i]['padded_tokens']<=.75*timing['w4-lexical',i]['padded_tokens'] and timing['w4-global',i]['total_s']<=.8*timing['w4-lexical',i]['total_s'] for i in (1,2)),
        quality=all(quality_ok(i) for i in (1,2)),
        resources=all(timing['w4-global',i]['model_bytes']<=.6*timing['fp32-global',i]['model_bytes'] and timing['w4-global',i]['total_s']<=timing['fp32-global',i]['total_s'] for i in (1,2)),
        audit=controls==6)
    return g,same

def main():
    p=argparse.ArgumentParser()
    for k in ('source','model','retrieval','runs','output'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X210-heldout-001/source-manifest.json').read_text())
    for base,hs in ((a.source,pin['data_hashes']),(a.model,pin['model_hashes'])):
        for f,h in hs.items():assert sha((base/f).read_bytes())==h
    rr=gzip.decompress((a.retrieval/'receipts.json.gz').read_bytes());assert sha(rr)==pin['x196_receipt_sha256']
    claims=read(a.source/'data/claims_dev.jsonl');corpus={r['doc_id']:r for r in read(a.source/'data/corpus.jsonl')}
    jobs,known,retrieved,truth,_=reconstruct(claims,corpus,json.loads(rr))
    keys={f'{q}/{d}/{m}':(q,d,m) for q,d,m in jobs};assert len(keys)==1873 and len(known)==339
    tok=Tokenizer.from_file(str(a.model/'tokenizer.json'));tok.no_padding();tok.enable_truncation(max_length=256,strategy='only_first')
    full=Tokenizer.from_file(str(a.model/'tokenizer.json'));full.no_padding();full.no_truncation()
    lengths={ident:len(tok.encode(*jobs[key][:2]).ids) for ident,key in keys.items()};assert sum(lengths.values())==281216
    out={};timing={};quality={};controls=0;receipts={};batches=0
    for arm in ARMS:
        prec,policy=arm.split('-');expected=expected_dispatch(lengths,policy)
        for i in (1,2):
            d=a.runs/f'{arm}-{i}';raw=gzip.decompress((d/'receipts.json.gz').read_bytes());dr=gzip.decompress((d/'dispatch.json.gz').read_bytes());t=json.loads((d/'timing.json').read_text())
            assert t['precision']==prec and t['policy']==policy and t['model_sha256']==pin['fp32_sha256' if prec=='fp32' else 'weight_only_model_sha256']
            assert t['model_bytes']==pin['fp32_bytes' if prec=='fp32' else 'weight_only_model_bytes']
            assert sha(raw)==t['receipt_sha256'] and sha(dr)==t['dispatch_sha256']
            rows=json.loads(raw);dispatch=json.loads(dr);lookup={r['id']:r for r in rows}
            assert [r['id'] for r in rows]==sorted(keys)
            for ident,key in keys.items():check(lookup[ident],key,jobs[key],full,tok)
            validate_dispatch(dispatch,expected,lookup,t)
            assert t['padded_tokens']==(472411 if policy=='lexical' else 282032)
            assert t['total_s']<600 and t['peak_rss_kib']<3*1024**2
            if not controls:
                for field in ('ids','lengths','pad_to','duplicate'):
                    z=copy.deepcopy(dispatch)
                    if field=='ids':z[0]['ids'][0],z[0]['ids'][1]=z[0]['ids'][1],z[0]['ids'][0]
                    elif field=='lengths':z[0]['lengths'][0]+=1
                    elif field=='pad_to':z[0]['pad_to']+=1
                    else:z[0]['ids'][1]=z[0]['ids'][0]
                    try:validate_dispatch(z,expected,lookup,t)
                    except AssertionError:controls+=1
                    else:raise AssertionError('corrupt dispatch accepted')
                ident=rows[0]['id'];key=keys[ident]
                for field,val in [('gate','INVALID'),('token_sha256','0'*64)]:
                    bad=copy.deepcopy(lookup[ident]);bad[field]=val
                    try:check(bad,key,jobs[key],full,tok)
                    except AssertionError:controls+=1
                    else:raise AssertionError('corrupt receipt accepted')
            out[arm,i]=lookup;timing[arm,i]=t;quality[arm,i]=measures(lookup,known,retrieved,truth);receipts[arm,i]=t['receipt_sha256'];batches+=len(dispatch)
    compares=[delta(out['fp32-global',i],out['w4-global',i]) for i in (1,2)]
    g,same=gates(out,timing,quality,compares,controls)
    encode=lambda d:{f'{arm}-{i}':v for (arm,i),v in d.items()}
    result=dict(gates=g,gate_pass=all(g.values()),rows=sum(len(v) for v in out.values()),batches=batches,controls=controls,comparisons=compares,invariance=same,timing=encode(timing),quality=encode(quality),receipts=encode(receipts),audit_s=time.perf_counter()-start)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(dict(gates=g,comparisons=compares,invariance=same,wall={k:v['total_s'] for k,v in result['timing'].items()},quality={k:v['modes']['top3'] for k,v in result['quality'].items()}),indent=2))
if __name__=='__main__':main()
