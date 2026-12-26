"""Run publisher FP32 lexical and global schedules on exact X197 token pairs."""
import argparse,gzip,json,math,pathlib,resource,time
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from .x197_run import ROOT,LABELS,blob,sha,tasks,read

POLICIES=('lexical','global')
def schedule(jobs,policy):
    key=lambda j:(j['effective_tokens'],j['id'])
    if policy=='lexical':return list(jobs)
    if policy=='global':return sorted(jobs,key=key)
    if policy=='window64':return [j for i in range(0,len(jobs),64) for j in sorted(jobs[i:i+64],key=key)]
    raise ValueError(policy)

def main():
    p=argparse.ArgumentParser()
    for k in ('source','model','retrieval','parent','output'):p.add_argument(k,type=pathlib.Path)
    p.add_argument('policy',choices=POLICIES);p.add_argument('fp32_model',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X205-heldout-001/source-manifest.json').read_text())
    assert ort.__version__=='1.21.0' and np.__version__=='2.2.6'
    for base,hashes in ((a.source,pin['data_hashes']),(a.model,pin['model_hashes'])):
        for fn,h in hashes.items():assert sha((base/fn).read_bytes())==h
    rr=gzip.decompress((a.retrieval/'receipts.json.gz').read_bytes());parent=gzip.decompress((a.parent/'receipts.json.gz').read_bytes())
    assert sha(rr)==pin['x196_receipt_sha256'] and sha(parent)==pin['x197_receipt_sha256'];prior=json.loads(parent)
    t=time.perf_counter();claims=read(a.source/'data/claims_dev.jsonl');docs={r['doc_id']:r for r in read(a.source/'data/corpus.jsonl')};jobs=tasks(claims,docs,json.loads(rr));prep_s=time.perf_counter()-t
    t=time.perf_counter();opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
    model_hash=sha(a.fp32_model.read_bytes());assert model_hash==pin['fp32_sha256']
    sess=ort.InferenceSession(str(a.fp32_model),sess_options=opts,providers=['CPUExecutionProvider']);assert {v.name for v in sess.get_inputs()}=={'input_ids','attention_mask'}
    tok=Tokenizer.from_file(str(a.model/'tokenizer.json'));tok.no_padding();tok.enable_truncation(max_length=256,strategy='only_first')
    full=Tokenizer.from_file(str(a.model/'tokenizer.json'));full.no_padding();full.no_truncation();load_s=time.perf_counter()-t
    import tokenizers
    assert tokenizers.__version__=='0.21.1'
    t=time.perf_counter();encoded={}
    for i in range(0,len(jobs),8):
        batch=jobs[i:i+8];pairs=[(j['premise'],j['hypothesis']) for j in batch];enc=tok.encode_batch(pairs);raw=full.encode_batch(pairs)
        for j,e,u,p0 in zip(batch,enc,raw,prior[i:i+8],strict=True):
            meta={k:j[k] for k in ('id','claim_id','doc_id','mode','indices')}|dict(input_sha256=sha(blob([j['premise'],j['hypothesis']])),token_sha256=sha(blob(e.ids)),raw_tokens=len(u.ids),effective_tokens=len(e.ids),truncated=len(e.ids)<len(u.ids),text_bytes=len(j['premise'].encode()))
            assert all(meta[k]==p0[k] for k in meta)
            encoded[j['id']]=e.ids;j.update(meta)
    assert len(jobs)==len(encoded)==len(prior)==1873
    token_s=time.perf_counter()-t;t=time.perf_counter();ordered=schedule(jobs,a.policy);sort_s=time.perf_counter()-t
    rows=[];dispatch=[];infer_s=0.;packing_s=0.;padded=0;effective=0
    for i in range(0,len(ordered),8):
        batch=ordered[i:i+8];t=time.perf_counter();seq=[encoded[j['id']] for j in batch];lengths=[len(s) for s in seq];m=max(lengths)
        ids=np.full((len(seq),m),1,dtype=np.int64);mask=np.zeros_like(ids)
        for k,s in enumerate(seq):ids[k,:len(s)]=s;mask[k,:len(s)]=1
        packing_s+=time.perf_counter()-t;t=time.perf_counter();logits=sess.run(None,{'input_ids':ids,'attention_mask':mask})[0];infer_s+=time.perf_counter()-t
        assert logits.shape==(len(batch),3) and np.isfinite(logits).all();padded+=ids.size;effective+=sum(lengths)
        dispatch.append({'ids':[j['id'] for j in batch],'lengths':lengths,'pad_to':m})
        for j,v in zip(batch,logits,strict=True):
            z=[float(x) for x in v];mx=max(z);pp=[math.exp(x-mx) for x in z];win=max(range(3),key=lambda k:pp[k]);prob=pp[win]/sum(pp)
            rows.append({k:v for k,v in j.items() if k not in ('premise','hypothesis')}|dict(logits=z,stance=LABELS[win],probability=prob,gate=LABELS[win] if LABELS[win]!='NEI' and prob>=.9 else None))
        if not (time.perf_counter()-start<600 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2):
            a.output.mkdir(parents=True,exist_ok=True)
            (a.output/'partial.json').write_bytes(blob(dict(status='cap_failure',rows=rows,dispatch=dispatch,total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
            raise RuntimeError('Registered resource cap reached')
    raw=blob(sorted(rows,key=lambda r:r['id']));dispatch_raw=blob(dispatch);a.output.mkdir(parents=True,exist_ok=True)
    (a.output/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0));(a.output/'dispatch.json.gz').write_bytes(gzip.compress(dispatch_raw,mtime=0))
    result=dict(policy=a.policy,total_s=time.perf_counter()-start,prepare_s=prep_s,load_s=load_s,token_s=token_s,sort_s=sort_s,packing_s=packing_s,inference_s=infer_s,steps=len(rows),batches=len(dispatch),effective_tokens=effective,padded_tokens=padded,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,model_bytes=a.fp32_model.stat().st_size,model_sha256=model_hash,precision='fp32',receipt_sha256=sha(raw),dispatch_sha256=sha(dispatch_raw),runtime=dict(onnxruntime=ort.__version__,tokenizers=tokenizers.__version__,numpy=np.__version__))
    (a.output/'timing.json').write_text(json.dumps(result,indent=2)+'\n');print(result,flush=True)
if __name__=='__main__':main()
