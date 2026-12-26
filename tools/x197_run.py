"""Actual local quantized cross-encoder on fixed claim/source pairs."""
import argparse,gzip,hashlib,json,math,pathlib,resource,time
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from .x196_run import sentences,read
ROOT=pathlib.Path(__file__).resolve().parents[1]
LABELS=('CONTRADICT','SUPPORT','NEI')
def blob(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def tasks(claims,docs,receipts):
    out={}
    for c,r in zip(claims,receipts,strict=True):
        qid=c['id'];q=c['claim'];assert qid==r['id'];known=set(c['cited_doc_ids']);assert {int(i) for i in c['evidence']}<=known
        retrieved={i for i,_ in r['docs']['full'][:3]}
        def add(i,mode,indices):
            k=f'{qid}/{i}/{mode}';doc=docs[i] if i!=-1 else None
            text=' '.join([doc['title'],*(doc['abstract'][j] for j in indices)]) if doc else ''
            out[k]=dict(id=k,claim_id=qid,doc_id=i,mode=mode,indices=indices,premise=text,hypothesis=q)
        add(-1,'empty',[])
        for i in sorted(known|retrieved):
            s=r['sentences'].get(str(i))
            if s is None:s=sentences(q,docs[i])
            add(i,'top3',sorted(x[0] for x in s['top'][:3]))
            if i in known:add(i,'full',list(range(len(docs[i]['abstract']))))
            if str(i) in c['evidence']:
                sets=[sorted(x['sentences']) for x in c['evidence'][str(i)]];add(i,'oracle',min(sets,key=lambda x:(len(x),x)))
    return [out[k] for k in sorted(out)]
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('model',type=pathlib.Path);p.add_argument('retrieval',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X197-heldout-001/source-manifest.json').read_text())
    for base,hashes in ((a.source,pin['data_hashes']),(a.model,pin['model_hashes'])):
        for fn,h in hashes.items():assert sha((base/fn).read_bytes())==h
    raw=gzip.decompress((a.retrieval/'receipts.json.gz').read_bytes());assert sha(raw)==pin['x196_receipt_sha256']
    cfg=json.loads((a.model/'config.json').read_text());assert cfg['id2label']=={'0':'contradiction','1':'entailment','2':'neutral'}
    t0=time.perf_counter();claims=read(a.source/'data/claims_dev.jsonl');docs={r['doc_id']:r for r in read(a.source/'data/corpus.jsonl')};jobs=tasks(claims,docs,json.loads(raw));prep_s=time.perf_counter()-t0
    t0=time.perf_counter();opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
    session=ort.InferenceSession(str(a.model/'model.onnx'),sess_options=opts,providers=['CPUExecutionProvider'])
    assert [x.name for x in session.get_inputs()]==['input_ids','attention_mask'] and session.get_outputs()[0].name=='logits'
    tok=Tokenizer.from_file(str(a.model/'tokenizer.json'));rawtok=Tokenizer.from_file(str(a.model/'tokenizer.json'));rawtok.no_truncation();rawtok.no_padding()
    tok.enable_truncation(max_length=256,strategy='only_first');tok.enable_padding(pad_id=1,pad_token='<pad>');load_s=time.perf_counter()-t0
    rows=[];infer_s=0.;token_s=0.;padded=0;effective=0
    for i in range(0,len(jobs),8):
        batch=jobs[i:i+8];pairs=[(j['premise'],j['hypothesis']) for j in batch];t0=time.perf_counter()
        untruncated=rawtok.encode_batch(pairs);enc=tok.encode_batch(pairs);ids=np.array([e.ids for e in enc],dtype=np.int64);mask=np.array([e.attention_mask for e in enc],dtype=np.int64);token_s+=time.perf_counter()-t0
        t0=time.perf_counter();logits=session.run(None,{'input_ids':ids,'attention_mask':mask})[0];infer_s+=time.perf_counter()-t0
        assert logits.shape==(len(batch),3) and np.isfinite(logits).all();padded+=ids.size;effective+=int(mask.sum())
        for j,e,u,v in zip(batch,enc,untruncated,logits,strict=True):
            n=sum(e.attention_mask);z=[float(x) for x in v];mx=max(z);pp=[math.exp(x-mx) for x in z];win=max(range(3),key=lambda k:pp[k]);prob=pp[win]/sum(pp)
            rows.append({k:j[k] for k in ('id','claim_id','doc_id','mode','indices')}|dict(input_sha256=sha(blob([j['premise'],j['hypothesis']])),token_sha256=sha(blob(e.ids[:n])),raw_tokens=len(u.ids),effective_tokens=n,truncated=n<len(u.ids),text_bytes=len(j['premise'].encode()),logits=z,stance=LABELS[win],probability=prob,gate=LABELS[win] if LABELS[win]!='NEI' and prob>=.9 else None))
        assert time.perf_counter()-start<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
    raw=blob(rows);a.output.mkdir(parents=True,exist_ok=True);(a.output/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    result=dict(total_s=time.perf_counter()-start,prepare_s=prep_s,load_s=load_s,token_s=token_s,inference_s=infer_s,steps=len(rows),batches=(len(rows)+7)//8,effective_tokens=effective,padded_tokens=padded,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,model_bytes=(a.model/'model.onnx').stat().st_size,receipt_sha256=sha(raw),runtime=dict(onnxruntime=ort.__version__))
    (a.output/'timing.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
