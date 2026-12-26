"""FP32 versus QUINT8 fixed-shape peer/padding control."""
import argparse,collections,gzip,json,math,pathlib,resource,time
import numpy as np,onnxruntime as ort,tokenizers
from tokenizers import Tokenizer
from tools.x197_run import ROOT,LABELS,blob,sha,tasks,read
CONDS=('tight','pad256','short','long','reversed')
def anchors(length):
    ordered=sorted(length,key=lambda k:(length[k],k));n=len(ordered);out={}
    for g in range(4):
        pool=ordered[n*g//4:n*(g+1)//4]
        for k in sorted(pool,key=lambda k:(sha(('X202/'+k).encode()),k))[:6]:out[k]=g
    return out
def group(k,length,cond):
    if cond=='tight':return [k],length[k],0
    if cond=='pad256':return [k],256,0
    if cond=='replicated':return [k]*8,256,0
    peers=sorted((v for v in length if v!=k),key=lambda j:(length[j],j),reverse=cond in ('long','reversed'))[:7]
    ids=[k]+peers
    return (list(reversed(ids)),256,7) if cond=='reversed' else (ids,256,0)
def vector(v):
    z=[float(x) for x in v];mx=max(z);p=[math.exp(x-mx) for x in z];i=max(range(3),key=lambda j:p[j]);prob=p[i]/sum(p);return dict(logits=z,stance=LABELS[i],probability=prob,gate=LABELS[i] if LABELS[i]!='NEI' and prob>=.9 else None)
def main():
    p=argparse.ArgumentParser()
    for n in ('source','model','retrieval','parent','output'):p.add_argument(n,type=pathlib.Path)
    p.add_argument('order',choices=('forward','reverse'));p.add_argument('precision',choices=('quint8','fp32'));p.add_argument('fp32_model',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X204-heldout-001/source-manifest.json').read_text())
    for b,hs in ((a.source,pin['data_hashes']),(a.model,pin['model_hashes'])):
        for fn,h in hs.items():assert sha((b/fn).read_bytes())==h
    assert (ort.__version__,tokenizers.__version__,np.__version__)==('1.21.0','0.21.1','2.2.6')
    rr=gzip.decompress((a.retrieval/'receipts.json.gz').read_bytes());pr=gzip.decompress((a.parent/'receipts.json.gz').read_bytes());assert sha(rr)==pin['x196_receipt_sha256'] and sha(pr)==pin['x197_receipt_sha256']
    original={r['id']:r for r in json.loads(pr)};j=tasks(read(a.source/'data/claims_dev.jsonl'),{x['doc_id']:x for x in read(a.source/'data/corpus.jsonl')},json.loads(rr))
    tok=Tokenizer.from_file(str(a.model/'tokenizer.json'));tok.no_padding();tok.enable_truncation(max_length=256,strategy='only_first')
    encoded={}
    for v in j:
        k=v['id'];e=tok.encode(v['premise'],v['hypothesis']);encoded[k]=e.ids
        assert sha(blob(e.ids))==original[k]['token_sha256'] and len(e.ids)==original[k]['effective_tokens'] and sha(blob([v['premise'],v['hypothesis']]))==original[k]['input_sha256']
    assert set(encoded)==set(original) and len(encoded)==1873;length={k:len(v) for k,v in encoded.items()};ak=anchors(length);assert len(ak)==24
    prep_s=time.perf_counter()-start;t=time.perf_counter();opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1;model_path=a.model/'model.onnx' if a.precision=='quint8' else a.fp32_model
    model_hash=sha(model_path.read_bytes());assert model_hash==(pin['model_hashes']['model.onnx'] if a.precision=='quint8' else pin['fp32_sha256'])
    sess=ort.InferenceSession(str(model_path),sess_options=opts,providers=['CPUExecutionProvider']);assert {v.name for v in sess.get_inputs()}=={'input_ids','attention_mask'};load_s=time.perf_counter()-t
    results=[];dispatch=[];tim=collections.defaultdict(collections.Counter)
    order=CONDS if a.order=='forward' else CONDS[::-1]
    for cond in order:
        for k in sorted(ak):
            t0=time.perf_counter();ids,m,target=group(k,length,cond);lengths=[length[x] for x in ids];x=np.full((len(ids),m),1,dtype=np.int64);mask=np.zeros_like(x)
            for i,j0 in enumerate(ids):x[i,:length[j0]]=encoded[j0];mask[i,:length[j0]]=1
            geom=sha(blob([x.tolist(),mask.tolist()]));t1=time.perf_counter();logits=sess.run(None,{'input_ids':x,'attention_mask':mask})[0];t2=time.perf_counter()
            assert logits.shape==(len(ids),3) and np.isfinite(logits).all()
            receipt=dict(anchor=k,quartile=ak[k],condition=cond,target_row=target,pad_to=m,ids=ids,lengths=lengths,token_hashes=[original[x]['token_sha256'] for x in ids],geometry_sha256=geom,outputs=[vector(v) for v in logits]);results.append(receipt);dispatch.append([cond,k])
            tim[cond].update(batches=1,rows=len(ids),effective_tokens=sum(lengths),padded_tokens=int(x.size),pack_s=t1-t0,inference_s=t2-t1,total_s=time.perf_counter()-t0)
            assert time.perf_counter()-start<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
    raw=blob(sorted(results,key=lambda r:(r['condition'],r['anchor'])));a.output.mkdir(parents=True,exist_ok=True);(a.output/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0));(a.output/'dispatch.json').write_bytes(blob(dispatch))
    timing=dict(order=a.order,precision=a.precision,model_sha256=model_hash,model_bytes=model_path.stat().st_size,conditions={k:dict(v) for k,v in tim.items()},prep_s=prep_s,load_s=load_s,total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipt_sha256=sha(raw),dispatch_sha256=sha(blob(dispatch)),source_pairs=1873,anchors=24)
    (a.output/'timing.json').write_text(json.dumps(timing,indent=2)+'\n');print(json.dumps(timing),flush=True)
if __name__=='__main__':main()
