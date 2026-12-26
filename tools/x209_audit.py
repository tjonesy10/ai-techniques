"""Independent verification of weight-only graph and inference receipts."""
import argparse,collections,copy,gzip,hashlib,json,pathlib,time
from tokenizers import Tokenizer
from tools.x197_audit import ROOT,read,sha,blob,reconstruct,check
from tools.x202_audit import derive,expected,verify,stats

CONDS=('tight','pad256','short','long','reversed')

def check_graph(source, target):
    import onnx
    from onnx import numpy_helper,helper,TensorProto
    a=onnx.load(str(source),load_external_data=False).graph;b=onnx.load(str(target),load_external_data=False).graph
    ai={x.name:x for x in a.initializer};bi={x.name:x for x in b.initializer}
    before={tuple(n.output):n for n in a.node};after={tuple(n.output):n for n in b.node}
    assert len(before)==len(a.node) and len(after)==len(b.node) and before.keys()==after.keys()
    eligible={k:n for k,n in before.items() if n.op_type=='MatMul' and n.input[1] in ai and len(ai[n.input[1]].dims)==2}
    assert eligible
    replaced=set();new=set()
    for k,n in before.items():
        r=after[k]
        if k not in eligible:
            assert n.SerializeToString()==r.SerializeToString()
            continue
        i=n.input[1];K,N=ai[i].dims;assert ai[i].data_type==TensorProto.FLOAT
        assert r.op_type=='MatMulNBits' and r.domain=='com.microsoft' and list(r.input)==[n.input[0],i+'_Q4',i+'_scales']
        attrs={v.name:helper.get_attribute_value(v) for v in r.attribute}
        assert attrs=={'K':K,'N':N,'bits':4,'block_size':128,'accuracy_level':1}
        w,scale=bi[r.input[1]],bi[r.input[2]];assert w.data_type==TensorProto.UINT8 and scale.data_type==TensorProto.FLOAT
        blocks=(K+127)//128;assert len(w.raw_data)==N*blocks*64 and len(scale.raw_data)==N*blocks*4
        replaced.add(i);new.update(r.input[1:])
    assert not (replaced & bi.keys()) and set(bi)==(set(ai)-replaced)|new
    for name in ai.keys()-replaced:assert ai[name].SerializeToString()==bi[name].SerializeToString()
    ops=collections.Counter(v.op_type for v in b.node);assert not ops['DynamicQuantizeLinear'] and not ops['QuantizeLinear']
    return dict(quantized_matmuls=len(eligible),unchanged_nodes=len(before)-len(eligible),unchanged_initializers=len(ai)-len(replaced),new_initializers=len(new),ops=dict(ops))

def main():
    p=argparse.ArgumentParser()
    for n in ('source','model','build_dir','fp32','retrieval','parent','x204','runs','output'):p.add_argument(n,type=pathlib.Path)
    a=p.parse_args();start=time.perf_counter();m=json.loads((ROOT/'runs/X209-heldout-001/source-manifest.json').read_text())
    for base,hs in ((a.source,m['data_hashes']),(a.model,m['model_hashes'])):
        for fn,h in hs.items():assert sha((base/fn).read_bytes())==h
    rr=gzip.decompress((a.retrieval/'receipts.json.gz').read_bytes());pr=gzip.decompress((a.parent/'receipts.json.gz').read_bytes());assert sha(rr)==m['x196_receipt_sha256'] and sha(pr)==m['x197_receipt_sha256']
    prior={v['id']:v for v in json.loads(pr)};dev=read(a.source/'data/claims_dev.jsonl');docs={v['doc_id']:v for v in read(a.source/'data/corpus.jsonl')}
    tok=Tokenizer.from_file(str(a.model/'tokenizer.json'));tok.no_padding();tok.enable_truncation(max_length=256,strategy='only_first')
    full=Tokenizer.from_file(str(a.model/'tokenizer.json'));full.no_padding();full.no_truncation()
    static=a.build_dir/'weight-only.onnx';assert sha(static.read_bytes())==m['weight_only_model_sha256'];build=json.loads((a.build_dir/'build.json').read_text())
    assert build['model_sha256']==m['weight_only_model_sha256'] and build['source_sha256']==m['fp32_sha256'] and build['model_bytes']==static.stat().st_size
    assert sha(a.fp32.read_bytes())==m['fp32_sha256'];graph=check_graph(a.fp32,static)
    jobs,_,_,_,_=reconstruct(dev,docs,json.loads(rr));enc={}
    for key,job in jobs.items():
        k=f'{key[0]}/{key[1]}/{key[2]}';check(prior[k],key,job,full,tok);enc[k]=tok.encode(*job[:2]).ids
    assert set(enc)==set(prior) and len(enc)==1873
    length={k:len(v) for k,v in enc.items()};all_ak,ordered=derive(length)
    ak={k:g for g in range(4) for k in sorted((i for i,v in all_ak.items() if v==g),key=lambda j:(sha(('X202/'+j).encode()),j))[:6]};assert len(ak)==24
    allm=[];timings=[];comparisons=[];controls=0;nr=0;raws=[]
    for rep in (1,2):
        d=a.runs/f'rep-{rep}';raw=gzip.decompress((d/'receipts.json.gz').read_bytes());dispatch=(d/'dispatch.json').read_bytes();t=json.loads((d/'timing.json').read_text())
        assert t['receipt_sha256']==sha(raw) and t['dispatch_sha256']==sha(dispatch) and t['precision']=='weight_only_nbits' and t['model_sha256']==m['weight_only_model_sha256']
        order=CONDS if rep==1 else CONDS[::-1];assert t['order']==('forward' if rep==1 else 'reverse') and json.loads(dispatch)==[[c,k] for c in order for k in sorted(ak)]
        rows=json.loads(raw);z={(x['condition'],x['anchor']):x for x in rows};assert len(z)==len(rows)==120
        for condition in CONDS:
            census=collections.Counter()
            for k,g in ak.items():
                rec=z[condition,k];ex=expected(k,condition,length,ordered);verify(rec,ex,k,g,condition,enc);nr+=len(rec['ids']);census.update(batches=1,rows=len(rec['ids']),effective_tokens=sum(rec['lengths']),padded_tokens=len(rec['ids'])*rec['pad_to'])
                if not controls:
                    for field,value in [('anchor','bad'),('ids',['bad']),('pad_to',-1),('geometry_sha256','0'*64),('token_hashes',['0'*64])]:
                        corrupted=copy.deepcopy(rec);corrupted[field]=value
                        try:verify(corrupted,ex,k,g,condition,enc)
                        except AssertionError:controls+=1
                        else:raise AssertionError('accepted corrupt receipt')
                    corrupted=copy.deepcopy(rec);corrupted['outputs'][0]['gate']='bad'
                    try:verify(corrupted,ex,k,g,condition,enc)
                    except AssertionError:controls+=1
                    else:raise AssertionError('accepted corrupt gate')
            assert all(t['conditions'][condition][k]==v for k,v in census.items())
        target=lambda c,k:z[c,k]['outputs'][z[c,k]['target_row']]
        comp={name:stats([(target(l,k),target(r,k)) for k in sorted(ak)]) for name,l,r in [('padding','tight','pad256'),('peers','short','long'),('order','long','reversed')]}
        comp['row_order_all']=stats([(v,w) for k in sorted(ak) for v,w in zip(z['long',k]['outputs'],reversed(z['reversed',k]['outputs']),strict=True)])
        allm.append(z);timings.append(t);comparisons.append(comp);raws.append(raw)
    assert controls==6
    replay=stats([(v,w) for k in allm[0] for v,w in zip(allm[0][k]['outputs'],allm[1][k]['outputs'],strict=True)])|dict(receipt_exact=raws[0]==raws[1])
    def historical(precision):
        d=a.x204/f'{precision}-1';raw=gzip.decompress((d/'receipts.json.gz').read_bytes());assert sha(raw)==m['historical_x204_receipt_hashes'][precision]
        z={(r['condition'],r['anchor']):r for r in json.loads(raw)};assert set(z)==set(allm[0])
        out=[]
        for actual in allm:
            out.append({c:stats([(z[c,k]['outputs'][z[c,k]['target_row']],actual[c,k]['outputs'][actual[c,k]['target_row']]) for k in sorted(ak)]) for c in CONDS})
        return out
    fp=historical('fp32');quant=historical('quint8')
    stable=lambda d:d['max_abs_logit']<=1e-4 and d['decision_flips']==0
    gates=dict(invariance=all(stable(d) for c in comparisons for d in c.values()) and stable(replay),model_bytes=static.stat().st_size<=.6*m['fp32_bytes'],fp32_agreement=all(d['decision_flips']<=2 for c in fp for d in c.values()),audit=True)
    result=dict(gates=gates,graph=graph,build=build,comparisons=comparisons,repeat=replay,fp32_comparison=fp,quint8_comparison=quant,timings=timings,verified_source_inputs=len(enc),verified_batches=240,verified_rows=nr,corruptions=controls,audit_s=time.perf_counter()-start)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:result[k] for k in ('gates','repeat','verified_rows','audit_s')},indent=2))
if __name__=='__main__':main()
