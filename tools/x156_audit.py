"""Independent array and parameter accounting; not an independent neural forward."""
import json,pathlib,hashlib,sys,math,statistics,copy
import numpy as np
import pyarrow.parquet as pq

ARMS=('separate','shared_512','shared_768','shared_1024','shared_1536','packed')
SEEDS=(53,67,79)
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
    assert all(len(r[k])==64 and all(c in '0123456789abcdef' for c in r[k]) for k in ('initial_backbone_sha256','final_model_sha256','initial_table_sha256','final_table_sha256','initial_probe_sha256'))
    assert r['initial_causal_prefix_max_delta']<=1e-5
    expected_starts=np.random.default_rng(2026+r['seed']).integers(0,lens['train']-64,size=(384,8),dtype=np.int64)
    assert r['train_starts_sha256']==sha(expected_starts.tobytes())
    table=(int(arm.split('_')[1]) if arm.startswith('shared_') else 1536)*16*4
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
        v=r['eval'][s];total=(lens[s]-1)//64
        old=np.random.default_rng(20261226).choice(total,n,replace=False)
        allowed=np.array(sorted(set(range(total))-set(old)))
        starts=np.random.default_rng(20261227).choice(allowed,n,replace=False)*64
        assert not set(v['starts']) & set(old*64)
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
            r=json.loads(p.read_text());assert r['arm']==arm and r['seed']==53;check(r,lens);repeat[arm]=r
    for s in SEEDS:
        assert len({r['initial_backbone_sha256'] for (a,ss),r in results.items() if ss==s})<=1
    complete=len(results)==18 and all(r['status']=='complete' for r in results.values())
    repeat_ok=set(repeat)=={'separate','shared_1024'} and all(r['status']=='complete' and r['final_model_sha256']==results[(a,53)]['final_model_sha256'] and r['train_starts_sha256']==results[(a,53)]['train_starts_sha256'] and all(abs(r['eval'][s]['nll']-results[(a,53)]['eval'][s]['nll'])<=1e-6 for s in ['validation','test']) for a,r in repeat.items())
    out=dict(complete=complete,repeat_ok=repeat_ok,arms={},receipts_checked=len(results)+len(repeat))
    for arm in ARMS:
        rows=[r for (a,_),r in results.items() if a==arm and r['status']=='complete']
        if not rows:continue
        out['arms'][arm]={'seeds':len(rows),'test_nll':statistics.mean(r['eval']['test']['nll'] for r in rows),'val_nll':statistics.mean(r['eval']['validation']['nll'] for r in rows),'seed_results':{r['seed']:r['eval']['test']['nll'] for r in rows},'fit_s':statistics.mean(r['fit_s'] for r in rows),'scoring_s':statistics.mean(r['scoring_s'] for r in rows),'peak_rss_kib':statistics.mean(r['peak_rss_kib'] for r in rows),'parameter_bytes':rows[0]['parameter_bytes'],'table_bytes':rows[0]['table_bytes'],'optimizer_bytes':rows[0]['optimizer_bytes']}
    if complete:
        a=out['arms'];sep=a['separate'];primary=a['shared_1024']
        differences={arm:[results[(arm,s)]['eval']['test']['nll']-results[('separate',s)]['eval']['test']['nll'] for s in SEEDS] for arm in ARMS if arm!='separate'}
        diffs=differences['shared_1024']
        gates=dict(noninferiority=primary['test_nll']-sep['test_nll']<=.02,seeds=sum(x<=.02 for x in diffs)>=2,table_bytes=3*primary['table_bytes']<=2*sep['table_bytes'],parameter_bytes=primary['parameter_bytes']<sep['parameter_bytes'],time=primary['fit_s']<=1.1*sep['fit_s'],repeat=repeat_ok)
        parity=dict(initial_tables=all(results[('packed',s)]['initial_table_sha256']==results[('separate',s)]['initial_table_sha256'] for s in SEEDS),initial_probe=all(results[('packed',s)]['initial_probe_sha256']==results[('separate',s)]['initial_probe_sha256'] for s in SEEDS),test_nll=all(abs(x)<=1e-6 for x in differences['packed']),val_nll=all(abs(results[('packed',s)]['eval']['validation']['nll']-results[('separate',s)]['eval']['validation']['nll'])<=1e-6 for s in SEEDS),parameter_bytes=a['packed']['parameter_bytes']==sep['parameter_bytes'])
        out.update(primary_gate=gates,passed=all(gates.values()),paired_differences=differences,packing_gate=parity,packing_passed=all(parity.values()),final_table_digest_equal=all(results[('packed',s)]['final_table_sha256']==results[('separate',s)]['final_table_sha256'] for s in SEEDS))
    reject=0
    ref=next((r for r in results.values() if r['status']=='complete'),None)
    if ref:
        for k in ('nll','window','hash','table','optimizer','causal','overlap','initial_causal'):
            r=copy.deepcopy(ref)
            if k=='nll':r['eval']['test']['nll']+=1
            elif k=='window':r['eval']['test']['starts'][0]=-1
            elif k=='hash':r['train_starts_sha256']='0'*64
            elif k=='table':r['table_bytes']+=4
            elif k=='optimizer':r['optimizer_bytes']+=4
            elif k=='causal':r['causal_prefix_max_delta']=1
            elif k=='overlap':r['eval']['test']['starts'][0]=int(np.random.default_rng(20261226).choice((lens['test']-1)//64,128,replace=False)[0]*64)
            elif k=='initial_causal':r['initial_causal_prefix_max_delta']=1
            try:check(r,lens)
            except AssertionError:reject+=1
        assert reject==8
    out['corruptions_rejected']=reject
    (d/'audit.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
