"""Derive private token arrays from pinned raw WikiText splits; emit only digest manifest."""
import argparse,hashlib,json,os,pathlib,resource,time
os.environ['TOKENIZERS_PARALLELISM']='false'
os.environ['RAYON_NUM_THREADS']='1'
from tokenizers import Tokenizer,models,pre_tokenizers,trainers
import tokenizers
import numpy as np
import pyarrow.parquet as pq
PIN={'train.parquet':'e83889baabc497075506f91975be5fac0d45c5290b6b20582c8cd1e853d0c9f7','validation.parquet':'204929b7ff9d6184953f867dedb860e40aa69c078fc1e54b3baaa8fb28511c4c','test.parquet':'5f1bea067869d04849c0f975a2b29c4ff47d867f484f5010ea5e861eab246d91','card.md':'d5aabf145d341366745ac703b5844c442c143943b6c77929481395c822b1c28c'}
def sha(x):return hashlib.sha256(x).hexdigest()
def rows(root,split):return pq.read_table(root/(split+'.parquet'),columns=['text']).column('text').to_pylist()
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('private',type=pathlib.Path);p.add_argument('manifest',type=pathlib.Path);a=p.parse_args()
    t=time.perf_counter();assert tokenizers.__version__=='0.22.2'
    for name,digest in PIN.items():assert sha((a.source/name).read_bytes())==digest
    a.private.mkdir(parents=True,exist_ok=True)
    tok=Tokenizer(models.BPE());tok.pre_tokenizer=pre_tokenizers.ByteLevel(add_prefix_space=False)
    trainer=trainers.BpeTrainer(vocab_size=1024,min_frequency=2,initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),special_tokens=[],show_progress=False)
    train=rows(a.source,'train');tt=time.perf_counter();tok.train_from_iterator((r+'\n' for r in train),trainer=trainer,length=len(train));fit=time.perf_counter()-tt
    serial=tok.to_str().encode();assert tok.get_vocab_size()==1024
    (a.private/'tokenizer.json').write_bytes(serial)
    meta={}
    for split in ('train','validation','test'):
        tt=time.perf_counter();rr=train if split=='train' else rows(a.source,split)
        # Limit batches to avoid all Encoding objects residing simultaneously.
        ids=[]
        for i in range(0,len(rr),256):
            encoded=tok.encode_batch([x+'\n' for x in rr[i:i+256]],add_special_tokens=False)
            arr=np.fromiter((j for e in encoded for j in e.ids),dtype=np.uint16)
            ids.append(arr)
        arr=np.concatenate(ids);assert int(arr.max())<1024
        np.save(a.private/(split+'.npy'),arr,allow_pickle=False)
        meta[split]=dict(tokens=len(arr),sha256=sha(arr.tobytes()),file_sha256=sha((a.private/(split+'.npy')).read_bytes()),encoding_s=time.perf_counter()-tt,rows=len(rr))
    result=dict(source_hashes=PIN,tokenizer_sha256=sha(serial),vocab_size=tok.get_vocab_size(),version=tokenizers.__version__,tokenizer_fit_s=fit,splits=meta,wall_s=time.perf_counter()-t,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    a.manifest.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
