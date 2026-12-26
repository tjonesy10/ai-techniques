"""Train-only byte-level BPE from pinned TinyShakespeare source; no raw outputs in repo."""
import argparse,hashlib,json,os,pathlib,resource,time
os.environ['TOKENIZERS_PARALLELISM']='false'
os.environ['RAYON_NUM_THREADS']='1'
from tokenizers import Tokenizer,models,pre_tokenizers,trainers
import tokenizers
import numpy as np
PIN={'input.txt':'86c4e6aa9db7c042ec79f339dcb96d42b0075e16b8fc2e86bf0ca57e2dc565ed','card.md':'63be274131353cf500e754466d791661b7dfe140b1d1d5f2211e19b19f5d42d0','split-reference.py':'d29d24fcd750a3f608393288cae9dad660f4ac5a9e43e2cc614f6c617be9bef6'}
SEEDS=(137,149,157)
def sha(x):return hashlib.sha256(x).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('private',type=pathlib.Path);p.add_argument('manifest',type=pathlib.Path);a=p.parse_args()
    start=time.perf_counter();assert tokenizers.__version__=='0.22.2'
    for k,v in PIN.items():assert sha((a.source/k).read_bytes())==v
    full=(a.source/'input.txt').read_text(encoding='utf-8');n=int(len(full)*.9);m=(len(full)-n)//2
    pieces={'train':full[:n],'validation':full[n:n+m],'test':full[n+m:]}
    assert ''.join(pieces.values())==full
    rows={k:v.splitlines(keepends=True) for k,v in pieces.items()}
    for k,v in rows.items():assert ''.join(v)==pieces[k]
    a.private.mkdir(parents=True,exist_ok=False)
    tok=Tokenizer(models.BPE());tok.pre_tokenizer=pre_tokenizers.ByteLevel(add_prefix_space=False)
    trainer=trainers.BpeTrainer(vocab_size=1024,min_frequency=2,initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),special_tokens=[],show_progress=False)
    t=time.perf_counter();tok.train_from_iterator(rows['train'],trainer=trainer,length=len(rows['train']));fit=time.perf_counter()-t
    serial=tok.to_str().encode();assert tok.get_vocab_size()==1024
    (a.private/'tokenizer.json').write_bytes(serial)
    meta={}
    for split,rr in rows.items():
        t=time.perf_counter();ids=[]
        for i in range(0,len(rr),256):
            encoded=tok.encode_batch(rr[i:i+256],add_special_tokens=False)
            ids.append(np.fromiter((j for e in encoded for j in e.ids),dtype=np.uint16))
        arr=np.concatenate(ids);assert arr.max()<1024
        path=a.private/(split+'.npy');np.save(path,arr,allow_pickle=False)
        meta[split]=dict(tokens=len(arr),sha256=sha(arr.tobytes()),file_sha256=sha(path.read_bytes()),encoding_s=time.perf_counter()-t,rows=len(rr),characters=len(pieces[split]),text_sha256=sha(pieces[split].encode()))
    result=dict(source_hashes=PIN,tokenizer_sha256=sha(serial),vocab_size=tok.get_vocab_size(),version=tokenizers.__version__,tokenizer_fit_s=fit,splits=meta,wall_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    a.manifest.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
