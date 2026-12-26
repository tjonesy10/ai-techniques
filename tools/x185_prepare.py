"""Prepare an exact frequency-ordered copy of frozen learned table rows, using only train text."""
import argparse,json,pathlib,time,resource
import numpy as np
from . import x160_run as base
from . import x184_train as old
ROWS=old.ROWS;PAGE=old.PAGE
def map_rows(prev,token,keys):
    prev=np.asarray(prev,dtype=np.int64);token=np.asarray(token,dtype=np.int64);key=prev*base.VOCAB+token;i=np.minimum(np.searchsorted(keys,key),len(keys)-1)
    return np.where(keys[i]==key,i,1152+(prev*65537+token*31337)%(ROWS-1152))
def ranking(tokens,keys):
    a=map_rows(tokens[:-1],tokens[1:],keys);first=tokens[::64];b=map_rows(np.full(len(first),1024,dtype=np.int64),first,keys)
    counts=np.bincount(a,minlength=ROWS)+np.bincount(b,minlength=ROWS);order=np.lexsort((np.arange(ROWS),-counts));inv=np.empty(ROWS,dtype=np.uint16);inv[order]=np.arange(ROWS,dtype=np.uint16);return counts,order,inv
def windows(n):
    v=np.arange((n-1)//64)
    for seed in (20261229,20261230,20261301,20261302,20261303,20261304):
        z=np.random.default_rng(seed).choice(v,48 if seed==20261304 else 128,replace=False);v=np.setdiff1d(v,z,assume_unique=True)
    assert len(v)>=48
    return np.random.default_rng(20261305).choice(v,48,replace=False)*64
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('manifest',type=pathlib.Path);p.add_argument('checkpoint',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args()
    t=time.perf_counter();d=base.source(a.source,a.manifest);w=windows(len(d['test']));assert max(w)+64<len(d['test']);meta=json.loads((a.checkpoint/'training.json').read_text());keys=base.select_keys(d['train'],1152);assert base.sha(keys.tobytes())==meta['dictionary_sha256']
    counts,order,inv=ranking(d['train'],keys);a.out.mkdir(parents=True,exist_ok=True);inv.tofile(a.out/'mapping.bin')
    raw=[]
    for i in range(1 if meta['arch']=='shared' else 3):
        arr=np.fromfile(a.checkpoint/f'site{i}.bin',dtype=np.float32).reshape(ROWS,16);assert base.sha(arr.tobytes())==meta['table_hashes'][i];raw.append(arr)
    name='site0.bin' if meta['arch']=='shared' else 'packed.bin';arr=np.concatenate(raw,axis=1);physical=arr[order];info=old.write_pages(a.out/name,physical)
    rc=dict(arch=meta['arch'],seed=meta['seed'],checkpoint_sha256=meta['final_model_sha256'],source_manifest_sha256=meta['source_manifest_sha256'],dictionary_sha256=meta['dictionary_sha256'],count_sha256=base.sha(counts.tobytes()),frequency_sum=int(counts.sum()),order_sha256=base.sha(order.tobytes()),mapping=old.digest_file(a.out/'mapping.bin'),file=name,file_info=info,test_windows=w.tolist(),packing_s=time.perf_counter()-t,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (a.out/'prepared.json').write_text(json.dumps(rc,indent=2)+'\n');print(meta['arch'],meta['seed'],rc['packing_s'],rc['frequency_sum'],flush=True)
if __name__=='__main__':main()
