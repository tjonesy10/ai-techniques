"""Independent array and parameter accounting; not an independent neural forward."""
import json,pathlib,hashlib,sys,math,statistics,copy
import numpy as np
import pyarrow.parquet as pq

ARMS=('plain','separate','shared_small','shared_equal')
SEEDS=(17,23,41)
PIN={'train.parquet':'e83889baabc497075506f91975be5fac0d45c5290b6b20582c8cd1e853d0c9f7','validation.parquet':'204929b7ff9d6184953f867dedb860e40aa69c078fc1e54b3baaa8fb28511c4c','test.parquet':'5f1bea067869d04849c0f975a2b29c4ff47d867f484f5010ea5e861eab246d91','card.md':'d5aabf145d341366745ac703b5844c442c143943b6c77929481395c822b1c28c'}
def sha(x):return hashlib.sha256(x).hexdigest()
def lengths(root):
    for f,d in PIN.items():assert sha((root/f).read_bytes())==d
    d={}
    for s in ('train','validation','test'):
        rows=pq.read_table(root/(s+'.parquet')).column('text').to_pylist()
        d[s]=sum(len(x.encode()) for x in rows)+len(rows)-1
    return d
def check(r,lens):
    arm=r['arm'];assert arm in ARMS and r['seed'] in SEEDS and r['source_hashes']==PIN
    assert r['bytes_lengths']==lens
    assert len(r['initial_backbone_sha256'])==64 and len(r['final_model_sha256'])==64
    expected_starts=np.random.default_rng(2026+r['seed']).integers(0,lens['train']-64,size=(384,8),dtype=np.int64)
    assert r['train_starts_sha256']==sha(expected_starts.tobytes())
    table={'plain':0,'separate':3*512*16*4,'shared_small':512*16*4,'shared_equal':1536*16*4}[arm]
    # Count independent from model code: two token/position embeddings, three
    # blocks including two layernorms, qkv/out and two FF layers, final norm/head.
    backbone=4*(256*48+64*48+3*(4*48+(48*144+144)+(48*48+48)+(48*96+96)+(96*48+48))+2*48+48*256+256)
    gates=4*3*(16*48+48*48+48) if arm!='plain' else 0
    tensors=42+(9 if arm!='plain' else 0)+(3 if arm=='separate' else 1 if arm!='plain' else 0)
    assert r['parameter_bytes']==backbone+gates+table and r['table_bytes']==table and r['parameter_tensors']==tensors
    assert r['train_tokens']==r['train_steps']*8*64 and r['train_steps']==len(r['train_losses'])
    assert all(math.isfinite(v) and v>=0 for v in r['train_losses'])
    assert 0<r['fit_s'] and r['completed_at_epoch']>=r['started_at_epoch']
    if r['status']!='complete':return
    assert r['train_steps']==384 and r['optimizer_bytes']==2*r['parameter_bytes']+4*tensors
    assert r['causal_prefix_max_delta']<=1e-5
    assert r['peak_rss_kib']<3*1024**2
    for s,n in [('validation',64),('test',128)]:
        v=r['eval'][s];starts=np.random.default_rng(20261226).choice((lens[s]-1)//64,n,replace=False)*64
        assert v['starts']==starts.tolist() and len(set(v['starts']))==n and all(0<=x and x+64<lens[s] for x in v['starts'])
        assert v['tokens']==n*64 and len(v['loss_sums'])==n
        assert all(math.isfinite(x) and x>=0 for x in v['loss_sums'])
        assert abs(sum(v['loss_sums'])/v['tokens']-v['nll'])<=1e-10
def main():
    root=pathlib.Path(sys.argv[1]);d=pathlib.Path(sys.argv[2]);lens=lengths(root)
    results={};repeat={}
    for seed in SEEDS:
        for arm in ARMS:
            p=d/f'{arm}-{seed}.json'
            if p.exists():
                r=json.loads(p.read_text());assert r['arm']==arm and r['seed']==seed;check(r,lens);results[(arm,seed)]=r
    for arm in ARMS:
        p=d/f'{arm}-repeat.json'
        if p.exists():
            r=json.loads(p.read_text());assert r['arm']==arm and r['seed']==17;check(r,lens);repeat[arm]=r
    for s in SEEDS:
        assert len({r['initial_backbone_sha256'] for (a,ss),r in results.items() if ss==s})<=1
    complete=len(results)==12 and all(r['status']=='complete' for r in results.values())
    repeat_ok=len(repeat)==4 and all(r['status']=='complete' and r['final_model_sha256']==results[(a,17)]['final_model_sha256'] and r['train_starts_sha256']==results[(a,17)]['train_starts_sha256'] and all(abs(r['eval'][s]['nll']-results[(a,17)]['eval'][s]['nll'])<=1e-6 for s in ['validation','test']) for a,r in repeat.items())
    out=dict(complete=complete,repeat_ok=repeat_ok,arms={},receipts_checked=len(results)+len(repeat))
    for arm in ARMS:
        rows=[r for (a,_),r in results.items() if a==arm and r['status']=='complete']
        if not rows:continue
        out['arms'][arm]={'seeds':len(rows),'test_nll':statistics.mean(r['eval']['test']['nll'] for r in rows),'val_nll':statistics.mean(r['eval']['validation']['nll'] for r in rows),'seed_results':{r['seed']:r['eval']['test']['nll'] for r in rows},'fit_s':statistics.mean(r['fit_s'] for r in rows),'scoring_s':statistics.mean(r['scoring_s'] for r in rows),'peak_rss_kib':statistics.mean(r['peak_rss_kib'] for r in rows),'parameter_bytes':rows[0]['parameter_bytes'],'table_bytes':rows[0]['table_bytes'],'optimizer_bytes':rows[0]['optimizer_bytes']}
    if complete:
        a=out['arms'];plain=a['plain'];sep=a['separate'];small=a['shared_small'];equal=a['shared_equal']
        diffs=[results[('shared_small',s)]['eval']['test']['nll']-results[('separate',s)]['eval']['test']['nll'] for s in SEEDS]
        gates=dict(noninferiority=small['test_nll']-sep['test_nll']<=.02,seeds=sum(x<=.02 for x in diffs)>=2,table_bytes=3*small['table_bytes']<=sep['table_bytes'],time=small['fit_s']<=1.1*sep['fit_s'],plain_gain=plain['test_nll']-small['test_nll']>=.02,repeat=repeat_ok)
        out.update(primary_gate=gates,passed=all(gates.values()),paired_differences=diffs,equal_capacity_gate=sep['test_nll']-equal['test_nll']>=.01 and sep['table_bytes']==equal['table_bytes'])
    reject=0
    ref=next((r for r in results.values() if r['status']=='complete'),None)
    if ref:
        for k in ('nll','window','hash','table','optimizer','causal'):
            r=copy.deepcopy(ref)
            if k=='nll':r['eval']['test']['nll']+=1
            elif k=='window':r['eval']['test']['starts'][0]=-1
            elif k=='hash':r['train_starts_sha256']='0'*64
            elif k=='table':r['table_bytes']+=4
            elif k=='optimizer':r['optimizer_bytes']+=4
            elif k=='causal':r['causal_prefix_max_delta']=1
            try:check(r,lens)
            except AssertionError:reject+=1
        assert reject==6
    out['corruptions_rejected']=reject
    (d/'audit.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
