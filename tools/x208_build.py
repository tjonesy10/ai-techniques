"""Construct static ONNX QDQ on a frozen, source-disjoint unlabeled calibration sample."""
import argparse,collections,gzip,hashlib,json,os,pathlib,resource,time
import numpy as np
from tokenizers import Tokenizer
from tools.x197_run import ROOT,sha,blob,read

def normalize(s):
    return ' '.join(s.casefold().split())

def select(train,dev,corpus,evalrows,n=32):
    excluded_ids={r['id'] for r in dev};excluded_text={normalize(r['claim']) for r in dev}
    forbidden={r['doc_id'] for r in evalrows if r['doc_id']>=0}
    eligible=[]
    for r in train:
        ids=sorted(set(r['cited_doc_ids'])-forbidden)
        if r['id'] not in excluded_ids and normalize(r['claim']) not in excluded_text and ids:
            assert ids[0] in corpus
            eligible.append((sha(('X206/'+str(r['id'])).encode()),r['id'],ids[0],r['claim']))
    eligible.sort()
    assert len(eligible)>=n
    return eligible[:n],len(eligible),len(forbidden)

def make_pairs(selected,corpus,tokenizer):
    tokens=[];receipts=[]
    for _,cid,did,claim in selected:
        sentences=[s for s in corpus[did]['abstract'] if s.strip()]
        for mode,premise in [('empty',''),('first3',' '.join(sentences[:3])),('full',' '.join(sentences))]:
            ids=tokenizer.encode(premise,claim).ids
            tokens.append(ids)
            receipts.append(dict(claim_id=cid,doc_id=did,mode=mode,input_sha256=sha(blob([premise,claim])),token_sha256=sha(blob(ids)),length=len(ids)))
    return tokens,receipts

def pack(tokens):
    x=[]
    for i in range(0,len(tokens),8):
        b=tokens[i:i+8];m=max(map(len,b));ids=np.full((len(b),m),1,dtype=np.int64);mask=np.zeros_like(ids)
        for j,v in enumerate(b):ids[j,:len(v)]=v;mask[j,:len(v)]=1
        x.append(dict(input_ids=ids,attention_mask=mask))
    return x

def inventory(path):
    import onnx
    graph=onnx.load(str(path),load_external_data=False).graph
    initializers={i.name:i for i in graph.initializer}
    qnodes=[n for n in graph.node if n.op_type in ('QuantizeLinear','DequantizeLinear')]
    return dict(ops=dict(collections.Counter(n.op_type for n in graph.node)),initializer_types=dict(collections.Counter(onnx.TensorProto.DataType.Name(i.data_type) for i in graph.initializer)),q_nodes=len(qnodes),q_scales_constant=sum(len(n.input)>1 and n.input[1] in initializers for n in qnodes),q_zero_points_constant=sum(len(n.input)>2 and n.input[2] in initializers for n in qnodes),dynamic_quantize_nodes=sum(n.op_type=='DynamicQuantizeLinear' for n in graph.node))

def main():
    import onnx,onnxruntime as ort,tokenizers
    from onnxruntime.quantization import CalibrationDataReader,CalibrationMethod,QuantFormat,QuantType,quantize_static
    from onnxruntime.quantization.shape_inference import quant_pre_process
    p=argparse.ArgumentParser()
    for k in ('source','model','fp32','parent','wheel','output'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();start=time.perf_counter();a.output.mkdir(parents=True,exist_ok=True)
    m=json.loads((ROOT/'runs/X208-heldout-001/source-manifest.json').read_text())
    assert sha(a.wheel.read_bytes())==m['onnx_wheel_sha256'] and sha(a.fp32.read_bytes())==m['fp32_sha256']
    assert (onnx.__version__,ort.__version__,tokenizers.__version__,np.__version__)==('1.17.0','1.21.0','0.21.1','2.2.6')
    for base,hs in ((a.source,m['data_hashes']),(a.model,m['model_hashes'])):
        for fn,h in hs.items():assert sha((base/fn).read_bytes())==h
    train=a.source/'data/claims_train.jsonl';assert sha(train.read_bytes())==m['train_claims_sha256']
    par=gzip.decompress((a.parent/'receipts.json.gz').read_bytes());assert sha(par)==m['x197_receipt_sha256']
    corpus={r['doc_id']:r for r in read(a.source/'data/corpus.jsonl')}
    chosen,eligible,forbidden=select(read(train),read(a.source/'data/claims_dev.jsonl'),corpus,json.loads(par))
    tok=Tokenizer.from_file(str(a.model/'tokenizer.json'));tok.no_padding();tok.enable_truncation(max_length=256,strategy='only_first')
    tokens,receipts=make_pairs(chosen,corpus,tok);batches=pack(tokens)
    assert len(tokens)==96 and len(batches)==12
    calib=dict(eligible=eligible,excluded_evaluation_docs=forbidden,rows=receipts,dispatch=[dict(ids=sha(blob(b['input_ids'].tolist())),mask=sha(blob(b['attention_mask'].tolist())),shape=list(b['input_ids'].shape)) for b in batches])
    assert sha(blob(calib))==m['expected_calibration_sha256']
    (a.output/'calibration.json').write_bytes(blob(calib))
    class Reader(CalibrationDataReader):
        def __init__(self):self.i=0
        def get_next(self):
            if self.i>=len(batches):return None
            out=batches[self.i];self.i+=1;return out
        def rewind(self):self.i=0
    pre=a.output/'preprocessed.onnx';out=a.output/'static.onnx'
    def stage(name):
        t=dict(stage=name,total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        (a.output/'progress.json').write_text(json.dumps(t,indent=2)+'\n')
        if t['total_s']>=300 or t['peak_rss_kib']>=4*1024**2:raise RuntimeError('Registered build cap exceeded')
        return t
    stage('calibration_selected')
    before=inventory(a.fp32);t=time.perf_counter()
    quant_pre_process(a.fp32,pre,skip_optimization=True,skip_onnx_shape=False,skip_symbolic_shape=False,auto_merge=True)
    pre_s=time.perf_counter()-t;stage('preprocessed');t=time.perf_counter()
    quantize_static(pre,out,Reader(),quant_format=QuantFormat.QDQ,op_types_to_quantize=['MatMul','Gemm','Gather'],per_channel=True,reduce_range=False,activation_type=QuantType.QInt8,weight_type=QuantType.QInt8,calibrate_method=CalibrationMethod.MinMax,calibration_providers=['CPUExecutionProvider'],extra_options={})
    quant_s=time.perf_counter()-t;stage('quantized');after=inventory(out);stage('inventory_done')
    # Calibrated constants must actually be materialized.
    assert after['q_nodes']>0 and after['q_scales_constant']==after['q_nodes'] and after['dynamic_quantize_nodes']==0
    result=dict(status='completed',model_sha256=sha(out.read_bytes()),model_bytes=out.stat().st_size,source_sha256=m['fp32_sha256'],preprocessed_sha256=sha(pre.read_bytes()),calibration_sha256=sha(blob(calib)),calibration_examples=len(tokens),before=before,after=after,preprocess_s=pre_s,quantization_s=quant_s,total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    stage('complete');(a.output/'build.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
