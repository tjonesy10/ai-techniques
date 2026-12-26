"""Independent verification of static QDQ calibration, resulting graph and inference receipts."""
import argparse,collections,copy,gzip,hashlib,json,pathlib,time
from tokenizers import Tokenizer
from tools.x197_audit import ROOT,read,sha,blob,reconstruct,check
from tools.x202_audit import derive,expected,verify,stats

CONDS=('tight','pad256','short','long','reversed')

def calibration_expected(train,dev,docs,prior,tokenizer):
    # Reconstruct from source, without importing the build selector/packer.
    dev_ids={x['id'] for x in dev}
    dev_words={tuple(x['claim'].casefold().split()) for x in dev}
    noncal={x['doc_id'] for x in prior if x['doc_id']>=0}
    priority=[]
    for row in train:
        if row['id'] in dev_ids or tuple(row['claim'].casefold().split()) in dev_words:continue
        available=[d for d in row['cited_doc_ids'] if d not in noncal]
        if not available:continue
        priority.append((hashlib.sha256(f"X206/{row['id']}".encode()).hexdigest(),row['id'],min(available),row['claim']))
    priority.sort();sample=priority[:32];rows=[];tokens=[]
    assert len(sample)==32 and len({v[1] for v in sample})==32
    for _,qid,did,q in sample:
        assert did not in noncal and qid not in dev_ids
        sentences=tuple(x for x in docs[did]['abstract'] if x.strip())
        for mode,text in zip(('empty','first3','full'),('', ' '.join(sentences[:3]),' '.join(sentences)),strict=True):
            v=tokenizer.encode(text,q).ids;tokens.append(v)
            rows.append(dict(claim_id=qid,doc_id=did,mode=mode,input_sha256=sha(blob([text,q])),token_sha256=sha(blob(v)),length=len(v)))
    dispatch=[]
    for i in range(0,len(tokens),8):
        b=tokens[i:i+8];size=max(map(len,b))
        ids=[v+[1]*(size-len(v)) for v in b];mask=[[1]*len(v)+[0]*(size-len(v)) for v in b]
        dispatch.append(dict(ids=sha(blob(ids)),mask=sha(blob(mask)),shape=[len(b),size]))
    return dict(eligible=len(priority),excluded_evaluation_docs=len(noncal),rows=rows,dispatch=dispatch)

def check_graph(path):
    import onnx
    g=onnx.load(str(path),load_external_data=False).graph
    names={x.name for x in g.initializer};ops=collections.Counter(x.op_type for x in g.node)
    q=[x for x in g.node if x.op_type in {'QuantizeLinear','DequantizeLinear'}]
    assert q and not ops['DynamicQuantizeLinear']
    assert all(len(x.input)>1 and x.input[1] in names for x in q)
    return dict(q_nodes=len(q),constant_scales=sum(x.input[1] in names for x in q),constant_zp=sum(len(x.input)>2 and x.input[2] in names for x in q),dynamic_quantize_nodes=ops['DynamicQuantizeLinear'],ops=dict(ops))

def main():
    p=argparse.ArgumentParser()
    for n in ('source','model','static_dir','retrieval','parent','x204','runs','output'):p.add_argument(n,type=pathlib.Path)
    a=p.parse_args();start=time.perf_counter();m=json.loads((ROOT/'runs/X206-heldout-001/source-manifest.json').read_text())
    for base,hs in ((a.source,m['data_hashes']),(a.model,m['model_hashes'])):
        for fn,h in hs.items():assert sha((base/fn).read_bytes())==h
    trainpath=a.source/'data/claims_train.jsonl';assert sha(trainpath.read_bytes())==m['train_claims_sha256']
    rr=gzip.decompress((a.retrieval/'receipts.json.gz').read_bytes());pr=gzip.decompress((a.parent/'receipts.json.gz').read_bytes());assert sha(rr)==m['x196_receipt_sha256'] and sha(pr)==m['x197_receipt_sha256']
    prior={v['id']:v for v in json.loads(pr)};dev=read(a.source/'data/claims_dev.jsonl');docs={v['doc_id']:v for v in read(a.source/'data/corpus.jsonl')}
    tok=Tokenizer.from_file(str(a.model/'tokenizer.json'));tok.no_padding();tok.enable_truncation(max_length=256,strategy='only_first')
    full=Tokenizer.from_file(str(a.model/'tokenizer.json'));full.no_padding();full.no_truncation()
    cal=calibration_expected(read(trainpath),dev,docs,list(prior.values()),tok);raw=(a.static_dir/'calibration.json').read_bytes();assert json.loads(raw)==cal and sha(raw)==m['calibration_sha256']
    static=a.static_dir/'static.onnx';assert sha(static.read_bytes())==m['static_model_sha256'];build=json.loads((a.static_dir/'build.json').read_text())
    assert build['model_sha256']==m['static_model_sha256'] and build['calibration_sha256']==m['calibration_sha256'] and build['model_bytes']==static.stat().st_size
    graph=check_graph(static);assert graph['q_nodes']==build['after']['q_nodes'] and graph['constant_scales']==build['after']['q_scales_constant'] and graph['constant_zp']==build['after']['q_zero_points_constant']
    jobs,_,_,_,_=reconstruct(dev,docs,json.loads(rr));enc={}
    for key,job in jobs.items():
        k=f'{key[0]}/{key[1]}/{key[2]}';check(prior[k],key,job,full,tok);enc[k]=tok.encode(*job[:2]).ids
    assert set(enc)==set(prior) and len(enc)==1873
    length={k:len(v) for k,v in enc.items()};all_ak,ordered=derive(length)
    ak={k:g for g in range(4) for k in sorted((i for i,v in all_ak.items() if v==g),key=lambda j:(sha(('X202/'+j).encode()),j))[:6]};assert len(ak)==24
    allm=[];timings=[];comparisons=[];controls=0;nr=0;raws=[]
    for rep in (1,2):
        d=a.runs/f'rep-{rep}';raw=gzip.decompress((d/'receipts.json.gz').read_bytes());dispatch=(d/'dispatch.json').read_bytes();t=json.loads((d/'timing.json').read_text())
        assert t['receipt_sha256']==sha(raw) and t['dispatch_sha256']==sha(dispatch) and t['precision']=='static_qdq' and t['model_sha256']==m['static_model_sha256']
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
    result=dict(gates=gates,calibration_rows=len(cal['rows']),calibration_batches=len(cal['dispatch']),source_disjoint_eligible=cal['eligible'],graph=graph,build=build,comparisons=comparisons,repeat=replay,fp32_comparison=fp,quint8_comparison=quant,timings=timings,verified_source_inputs=len(enc),verified_batches=240,verified_rows=nr,corruptions=controls,audit_s=time.perf_counter()-start)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:result[k] for k in ('gates','repeat','verified_rows','audit_s')},indent=2))
if __name__=='__main__':main()
