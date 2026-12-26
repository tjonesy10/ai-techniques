"""Independently audit matched FP32 and QUINT8 fixed input geometries and drift."""
import argparse,collections,copy,gzip,json,pathlib,time
from tokenizers import Tokenizer
from tools.x197_audit import ROOT,read,sha,blob,reconstruct,check
from tools.x202_audit import derive,expected,verify,stats
CONDS=('tight','pad256','short','long','reversed')
def main():
    p=argparse.ArgumentParser()
    for n in ('source','model','fp32_model','retrieval','parent','x202','runs','output'):p.add_argument(n,type=pathlib.Path)
    a=p.parse_args();t0=time.perf_counter();pin=json.loads((ROOT/'runs/X204-heldout-001/source-manifest.json').read_text())
    for b,hs in ((a.source,pin['data_hashes']),(a.model,pin['model_hashes'])):
        for fn,h in hs.items():assert sha((b/fn).read_bytes())==h
    assert sha(a.fp32_model.read_bytes())==pin['fp32_sha256']
    rr=gzip.decompress((a.retrieval/'receipts.json.gz').read_bytes());pr=gzip.decompress((a.parent/'receipts.json.gz').read_bytes());assert sha(rr)==pin['x196_receipt_sha256'] and sha(pr)==pin['x197_receipt_sha256']
    parent={r['id']:r for r in json.loads(pr)};jobs,_,_,_,_=reconstruct(read(a.source/'data/claims_dev.jsonl'),{v['doc_id']:v for v in read(a.source/'data/corpus.jsonl')},json.loads(rr))
    tok=Tokenizer.from_file(str(a.model/'tokenizer.json'));tok.no_padding();tok.enable_truncation(max_length=256,strategy='only_first');full=Tokenizer.from_file(str(a.model/'tokenizer.json'));full.no_padding();full.no_truncation()
    enc={}
    for key,job in jobs.items():
        k=f'{key[0]}/{key[1]}/{key[2]}';check(parent[k],key,job,full,tok);enc[k]=tok.encode(*job[:2]).ids
    assert set(enc)==set(parent) and len(enc)==1873
    length={k:len(v) for k,v in enc.items()};all_ak,ordered=derive(length)
    ak={k:g for g in range(4) for k in sorted((i for i,v in all_ak.items() if v==g),key=lambda j:(sha(('X202/'+j).encode()),j))[:6]};assert len(ak)==24
    comp={};controls=0;count=0;timings={};receipts={};repeats={}
    for precision in ('quint8','fp32'):
        rr2=[];tim=[]
        for rep in (1,2):
            d=a.runs/f'{precision}-{rep}';raw=gzip.decompress((d/'receipts.json.gz').read_bytes());dispatch=(d/'dispatch.json').read_bytes();t=json.loads((d/'timing.json').read_text())
            assert t['receipt_sha256']==sha(raw) and t['dispatch_sha256']==sha(dispatch) and t['precision']==precision and t['model_sha256']==(pin['fp32_sha256'] if precision=='fp32' else pin['model_hashes']['model.onnx']) and t['anchors']==24
            order=CONDS if rep==1 else CONDS[::-1];assert t['order']==('forward' if rep==1 else 'reverse') and json.loads(dispatch)==[[c,k] for c in order for k in sorted(ak)]
            rows=json.loads(raw);m={(z['condition'],z['anchor']):z for z in rows};assert len(m)==len(rows)==120
            for c in CONDS:
                census=collections.Counter()
                for k,g in ak.items():
                    z=m[c,k];ex=expected(k,c,length,ordered);verify(z,ex,k,g,c,enc);count+=len(z['ids']);census.update(batches=1,rows=len(z['ids']),effective_tokens=sum(z['lengths']),padded_tokens=len(z['ids'])*z['pad_to'])
                    if not controls:
                        for i in range(6):
                            v=copy.deepcopy(z)
                            if i==0:v['anchor']='bad'
                            elif i==1:v['ids'][0]='bad'
                            elif i==2:v['pad_to']+=1
                            elif i==3:v['geometry_sha256']='0'*64
                            elif i==4:v['token_hashes'][0]='0'*64
                            elif i==5:v['outputs'][0]['gate']='bad'
                            try:verify(v,ex,k,g,c,enc)
                            except AssertionError:controls+=1
                            else:raise AssertionError('bad receipt accepted')
                assert all(t['conditions'][c][k]==v for k,v in census.items())
            rr2.append((raw,m));tim.append(t)
        timings[precision]=tim;receipts[precision]=rr2[0][1]
        a0,a1=rr2[0][1],rr2[1][1];pairs=[(v,w) for k in a0 for v,w in zip(a0[k]['outputs'],a1[k]['outputs'],strict=True)]
        repeats[precision]=dict(receipt_exact=rr2[0][0]==rr2[1][0],**stats(pairs))
        comp[precision]={}
        for i,(raw,z) in enumerate(rr2,1):
            target=lambda c,k:z[c,k]['outputs'][z[c,k]['target_row']]
            c={}
            for n,l,r in [('padding','tight','pad256'),('peers','short','long'),('order','long','reversed')]:
                c[n]=stats([(target(l,k),target(r,k)) for k in sorted(ak)])
                c[n]['quartiles']={str(g):stats([(target(l,k),target(r,k)) for k in sorted(ak) if ak[k]==g]) for g in range(4)}
            c['row_order_all']=stats([(v,w) for k in sorted(ak) for v,w in zip(z['long',k]['outputs'],reversed(z['reversed',k]['outputs']),strict=True)])
            comp[precision][str(i)]=c
    assert controls==6
    old=gzip.decompress((a.x202/'receipts.json.gz').read_bytes());assert sha(old)==pin['x202_receipt_sha256'];oldmap={(r['condition'],r['anchor']):r for r in json.loads(old)}
    quant=receipts['quint8'];fp=receipts['fp32'];prior=stats([(v,w) for k in quant for v,w in zip(quant[k]['outputs'],oldmap[k]['outputs'],strict=True)])
    cross={c:stats([(quant[c,k]['outputs'][quant[c,k]['target_row']],fp[c,k]['outputs'][fp[c,k]['target_row']]) for k in sorted(ak)]) for c in CONDS}
    gates=dict(fp32_invariance=all(r['peers']['max_abs_logit']<=1e-4 and r['peers']['decision_flips']==0 for r in comp['fp32'].values()),quant_drift=all(r['peers']['median_abs_logit']>1e-2 for r in comp['quint8'].values()),audit=True)
    ret=dict(gates=gates,gate_pass=all(gates.values()),comparisons=comp,within_precision_repeat=repeats,quant_vs_x202=prior,quant_vs_fp32=cross,timings=timings,verified_source_inputs=1873,verified_batches=480,verified_model_rows=count,corruptions_rejected=controls,audit_s=time.perf_counter()-t0)
    a.output.write_text(json.dumps(ret,indent=2,sort_keys=True)+'\n');print(json.dumps({k:ret[k] for k in ('gates','within_precision_repeat','quant_vs_x202','verified_model_rows','audit_s')},indent=2),flush=True)
if __name__=='__main__':main()
