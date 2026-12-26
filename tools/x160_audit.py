"""Independent array and parameter accounting; not an independent neural forward."""
import json,pathlib,hashlib,sys,math,statistics,copy,collections,functools
import numpy as np
import pyarrow.parquet as pq

ARMS=('separate','shared_1536','reserved768','reserved1152')
SEEDS=(101,109,127)
PIN={'train.parquet':'e83889baabc497075506f91975be5fac0d45c5290b6b20582c8cd1e853d0c9f7','validation.parquet':'204929b7ff9d6184953f867dedb860e40aa69c078fc1e54b3baaa8fb28511c4c','test.parquet':'5f1bea067869d04849c0f975a2b29c4ff47d867f484f5010ea5e861eab246d91','card.md':'d5aabf145d341366745ac703b5844c442c143943b6c77929481395c822b1c28c'}
def sha(x):return hashlib.sha256(x).hexdigest()
DATA={}
def lengths(raw,root,manifest,repeat):
    for f,d in PIN.items():assert sha((raw/f).read_bytes())==d
    m=json.loads(manifest.read_text());r=json.loads(repeat.read_text())
    assert m['source_hashes']==r['source_hashes']==PIN and m['vocab_size']==r['vocab_size']==1024 and m['version']==r['version']=='0.22.2'
    assert m['tokenizer_sha256']==r['tokenizer_sha256']==sha((root/'tokenizer.json').read_bytes())
    for s in ('train','validation','test'):
        a=m['splits'][s];b=r['splits'][s]
        assert all(a[k]==b[k] for k in ('tokens','sha256','file_sha256','rows'))
        file=root/(s+'.npy');assert sha(file.read_bytes())==a['file_sha256']
        arr=np.load(file,allow_pickle=False);assert arr.dtype==np.uint16 and len(arr)==a['tokens'] and int(arr.max())<1024 and sha(arr.tobytes())==a['sha256']
        DATA[s]=arr
    return {s:len(a) for s,a in DATA.items()}
@functools.lru_cache(None)
def keys_for(n):
    if n==0:return np.zeros(0,dtype=np.int64)
    train=DATA['train'];counts=np.bincount(train[:-1].astype('int64')*1024+train[1:],minlength=1048576)
    ranked=sorted(range(1048576),key=lambda k:(-int(counts[k]),k))
    return np.array(sorted(ranked[:n]),dtype=np.int64)
def collision_check(split,starts,rows,keys):
    counts=collections.Counter()
    for start in np.asarray(starts).ravel():
        x=DATA[split][start:start+64].astype(np.int64)
        counts.update((np.r_[1024,x[:-1]]*1024+x).tolist())
    mapping={int(k):i for i,k in enumerate(keys)}
    buckets=collections.defaultdict(list)
    for k,count in counts.items():
        row=mapping.get(k,len(keys)+((k//1024)*65537+(k%1024)*31337)%(rows-len(keys)))
        buckets[row].append((k,count))
    colliding=[(k,count) for values in buckets.values() if len(values)>1 for k,count in values]
    return dict(observed_distinct=len(counts),occupied=len(buckets),colliding_keys=len(colliding),colliding_occurrences=sum(v for k,v in colliding),occurrences=sum(counts.values()),reserved_observed=sum(k in mapping for k in counts),reserved_colliding=sum(k in mapping for k,v in colliding))
def evaluation_starts(total,n):
    return np.random.default_rng(20261229).choice(total,n,replace=False)*64
def check(r,lens):
    arm=r['arm'];assert arm in ARMS and r['seed'] in SEEDS and r['source_hashes']==PIN
    assert r['bytes_lengths']==lens
    assert all(len(r[k])==64 and all(c in '0123456789abcdef' for c in r[k]) for k in ('initial_backbone_sha256','final_model_sha256','initial_table_sha256','final_table_sha256','initial_probe_sha256'))
    assert r['initial_causal_prefix_max_delta']<=1e-5
    expected_starts=np.random.default_rng(2026+r['seed']).integers(0,lens['train']-64,size=(512,8),dtype=np.int64)
    assert r['train_starts_sha256']==sha(expected_starts.tobytes())
    table=(3072 if arm=='separate' else 1536)*16*4
    keys=keys_for(int(arm[8:]) if arm.startswith('reserved') else 0)
    assert r['dictionary_sha256']==sha(keys.tobytes()) and r['dictionary_bytes']==keys.nbytes and r['dictionary_s']>=0
    # Count independent from model code: two token/position embeddings, three
    # blocks including two layernorms, qkv/out and two FF layers, final norm/head.
    backbone=4*(1024*48+64*48+3*(4*48+(48*144+144)+(48*48+48)+(48*96+96)+(96*48+48))+2*48+48*1024+1024)
    gates=4*3*(16*48+48*48+48) if arm!='plain' else 0
    tensors=42+(9 if arm!='plain' else 0)+(3 if arm=='separate' else 1 if arm!='plain' else 0)
    assert r['parameter_bytes']==backbone+gates+table and r['table_bytes']==table and r['parameter_tensors']==tensors
    assert r['train_tokens']==r['train_steps']*8*64 and r['train_steps']==len(r['train_losses'])
    assert all(math.isfinite(v) and v>=0 for v in r['train_losses'])
    assert 0<r['fit_s'] and r['completed_at_epoch']>=r['started_at_epoch']
    if r['status']!='complete':return
    assert r['train_steps']==512 and r['optimizer_bytes']==2*r['parameter_bytes']+4*tensors
    assert r['causal_prefix_max_delta']<=1e-5
    assert r['peak_rss_kib']<3*1024**2
    for s,n in [('validation',64),('test',128)]:
        v=r['eval'][s];total=(lens[s]-1)//64
        starts=evaluation_starts(total,n)
        assert v['starts']==starts.tolist() and len(set(v['starts']))==n and all(0<=x and x+64<lens[s] for x in v['starts'])
        assert v['tokens']==n*64 and len(v['loss_sums'])==n
        assert all(math.isfinite(x) and x>=0 for x in v['loss_sums'])
        assert abs(sum(v['loss_sums'])/v['tokens']-v['nll'])<=1e-10
    rows=1024 if arm=='separate' else 1536
    assert len(r['batch1_forward_s'])==64 and all(t>0 for t in r['batch1_forward_s']) and abs(float(np.median(r['batch1_forward_s']))-r['batch1_median_s'])<1e-12
    for split,starts in [('train',expected_starts),('test',r['eval']['test']['starts'])]:
        expected=collision_check(split,starts,rows,keys)
        assert expected==r['collisions'][split] and expected['reserved_colliding']==0
def main():
    raw=pathlib.Path(sys.argv[1]);root=pathlib.Path(sys.argv[2]);d=pathlib.Path(sys.argv[3]);manifest=d/'tokenizer-a.json';lens=lengths(raw,root,manifest,d/'tokenizer-b.json')
    results={};repeat={}
    for seed in SEEDS:
        for arm in ARMS:
            p=d/f'{arm}-{seed}.json'
            if p.exists():
                r=json.loads(p.read_text());assert r['arm']==arm and r['seed']==seed;assert r['derived_manifest_sha256']==sha(manifest.read_bytes());check(r,lens);results[(arm,seed)]=r
    for arm in ARMS:
        p=d/f'{arm}-repeat.json'
        if p.exists():
            r=json.loads(p.read_text());assert r['arm']==arm and r['seed']==SEEDS[0];assert r['derived_manifest_sha256']==sha(manifest.read_bytes());check(r,lens);repeat[arm]=r
    for s in SEEDS:
        assert len({r['initial_backbone_sha256'] for (a,ss),r in results.items() if ss==s})<=1
    complete=len(results)==12 and all(r['status']=='complete' for r in results.values())
    repeat_ok=set(repeat)=={'shared_1536','reserved768'} and all(r['status']=='complete' and r['final_model_sha256']==results[(a,SEEDS[0])]['final_model_sha256'] and r['train_starts_sha256']==results[(a,SEEDS[0])]['train_starts_sha256'] and all(abs(r['eval'][s]['nll']-results[(a,SEEDS[0])]['eval'][s]['nll'])<=1e-6 for s in ['validation','test']) for a,r in repeat.items())
    out=dict(complete=complete,repeat_ok=repeat_ok,arms={},receipts_checked=len(results)+len(repeat))
    for arm in ARMS:
        rows=[r for (a,_),r in results.items() if a==arm and r['status']=='complete']
        if not rows:continue
        out['arms'][arm]={'seeds':len(rows),'test_nll':statistics.mean(r['eval']['test']['nll'] for r in rows),'val_nll':statistics.mean(r['eval']['validation']['nll'] for r in rows),'seed_results':{r['seed']:r['eval']['test']['nll'] for r in rows},'fit_s':statistics.mean(r['fit_s'] for r in rows),'scoring_s':statistics.mean(r['scoring_s'] for r in rows),'peak_rss_kib':statistics.mean(r['peak_rss_kib'] for r in rows),'parameter_bytes':rows[0]['parameter_bytes'],'dictionary_bytes':rows[0]['dictionary_bytes'],'dictionary_s':statistics.mean(r['dictionary_s'] for r in rows),'train_colliding_occurrence_fraction':statistics.mean(r['collisions']['train']['colliding_occurrences']/r['collisions']['train']['occurrences'] for r in rows),'test_colliding_occurrence_fraction':statistics.mean(r['collisions']['test']['colliding_occurrences']/r['collisions']['test']['occurrences'] for r in rows),'table_bytes':rows[0]['table_bytes'],'optimizer_bytes':rows[0]['optimizer_bytes'],'batch1_median_s':statistics.mean(r['batch1_median_s'] for r in rows)}
    if complete:
        a=out['arms'];sep=a['separate'];primary=a['reserved768'];shared=a['shared_1536']
        differences={arm:[results[(arm,s)]['eval']['test']['nll']-results[('shared_1536',s)]['eval']['test']['nll'] for s in SEEDS] for arm in ARMS if arm!='shared_1536'}
        diffs=differences['reserved768'];sep_diffs=[results[('reserved768',s)]['eval']['test']['nll']-results[('separate',s)]['eval']['test']['nll'] for s in SEEDS]
        gates=dict(improvement=shared['test_nll']-primary['test_nll']>=.005,seeds=sum(x<0 for x in diffs)>=2,table_bytes=primary['table_bytes']==shared['table_bytes'],parameter_dictionary=primary['parameter_bytes']+primary['dictionary_bytes']<=.95*sep['parameter_bytes'],time=primary['fit_s']+primary['dictionary_s']<=1.25*shared['fit_s'],noninferior=primary['test_nll']-sep['test_nll']<=.02,noninferior_seeds=sum(x<=.02 for x in sep_diffs)>=2,repeat=repeat_ok)
        out.update(primary_gate=gates,passed=all(gates.values()),paired_differences=differences,primary_vs_separate=sep_diffs)
    reject=0
    ref=next((r for r in results.values() if r['status']=='complete'),None)
    if ref:
        for k in ('nll','window','hash','table','optimizer','causal','overlap','initial_causal','dict','collision'):
            r=copy.deepcopy(ref)
            if k=='nll':r['eval']['test']['nll']+=1
            elif k=='window':r['eval']['test']['starts'][0]=-1
            elif k=='hash':r['train_starts_sha256']='0'*64
            elif k=='table':r['table_bytes']+=4
            elif k=='optimizer':r['optimizer_bytes']+=4
            elif k=='causal':r['causal_prefix_max_delta']=1
            elif k=='overlap':r['eval']['test']['starts'][1]=r['eval']['test']['starts'][0]
            elif k=='initial_causal':r['initial_causal_prefix_max_delta']=1
            elif k=='dict':r['dictionary_sha256']='f'*64
            elif k=='collision':r['collisions']['train']['colliding_keys']+=1
            try:check(r,lens)
            except AssertionError:reject+=1
        assert reject==10
    out['corruptions_rejected']=reject
    (d/'audit.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
