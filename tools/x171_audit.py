"""Independent scalar optimizer equations, heldout window and receipt accounting."""
import sys, pathlib, json, hashlib, math, statistics, copy
import numpy as np
ARMS=('adamw','row_adamw','adagrad','row_adagrad')
SEEDS=(193,197,199)
def sha(b):return hashlib.sha256(b).hexdigest()
def scalar_reference():
    init=[[1.,-2.,3.],[.5,0.,-1.]]
    grads=[[[1.,0.,-2.],[0.,.5,1.]],[[0.,-3.,.5],[2.,0.,0.]],[[.2,-.1,0.],[0.,0.,0.]]]
    out={}
    for arm in ARMS:
        p=copy.deepcopy(init);m=[[0.]*3 for _ in range(2)];v=[[0.]*3 for _ in range(2)];seq=[]
        for t,g in enumerate(grads,1):
            for i in range(2):
                rowvar=sum(x*x for x in g[i])/3
                for j in range(3):
                    squared=rowvar if arm.startswith('row_') else g[i][j]**2
                    if arm.endswith('adamw'):
                        m[i][j]=.9*m[i][j]+.1*g[i][j]
                        v[i][j]=.999*v[i][j]+.001*squared
                        p[i][j]=(1-.003*.01)*p[i][j]-.003*(m[i][j]/(1-.9**t))/(math.sqrt(v[i][j]/(1-.999**t))+1e-8)
                    else:
                        v[i][j]+=squared;p[i][j]-=.01*g[i][j]/(math.sqrt(v[i][j])+1e-8)
            seq.append(copy.deepcopy(p))
        out[arm]=dict(sequence=seq,state_bytes=(2 if arm.startswith('row_') else 6)*8+(6*8 if arm.endswith('adamw') else 0))
    return out
def check_probe(observed):
    expected=scalar_reference()
    for arm in ARMS:
        assert observed[arm]['state_bytes']==expected[arm]['state_bytes']
        assert np.max(np.abs(np.array(observed[arm]['sequence'])-np.array(expected[arm]['sequence'])))<1e-12
def starts(length,n):
    T=(length-1)//64
    first=set(np.random.default_rng(20261229).choice(T,n,replace=False).tolist())
    pool=[i for i in range(T) if i not in first]
    second=set(np.random.default_rng(20261230).choice(pool,n,replace=False).tolist())
    pool=[i for i in pool if i not in second]
    third=np.random.default_rng(20261301).choice(pool,n,replace=False)
    assert not set(third.tolist()) & (first|second)
    return (third*64).tolist()
def main():
    if sys.argv[1]=='probe':
        from .x171_run import scalar_probe
        check_probe(scalar_probe());print('12 independent scalar-update snapshots verified');return
    corpus=sys.argv[1];root=pathlib.Path(sys.argv[2]);prior=pathlib.Path(sys.argv[3]);dest=pathlib.Path(sys.argv[4])
    manifest=prior/'tokenizer-a.json';m=json.loads(manifest.read_text());repeat=json.loads((prior/'tokenizer-b.json').read_text());assert m['source_hashes']==repeat['source_hashes'];assert sha((root/'tokenizer.json').read_bytes())==m['tokenizer_sha256']==repeat['tokenizer_sha256']
    arrays={}
    for s,a in m['splits'].items():
        b=repeat['splits'][s];assert all(a[k]==b[k] for k in ('tokens','sha256','file_sha256','rows'))
        p=root/(s+'.npy');assert sha(p.read_bytes())==a['file_sha256'];x=np.load(p,allow_pickle=False)
        assert x.dtype==np.uint16 and len(x)==a['tokens'] and sha(x.tobytes())==a['sha256'];arrays[s]=x
    train=arrays['train'];counts=np.bincount(train[:-1].astype('int64')*1024+train[1:],minlength=1048576)
    keys=np.array(sorted(sorted(range(1048576),key=lambda k:(-int(counts[k]),k))[:1152]),dtype=np.int64)
    # Analytical sizes from fixed architecture; independently known X166 full parameters.
    table_bytes=1536*16*4;parameter_bytes=782464-1152*8;backbone_bytes=parameter_bytes-table_bytes
    def check(r):
        arm=r['arm'];assert arm in ARMS and r['seed'] in SEEDS and r['corpus']==corpus
        assert r['source_manifest_sha256']==sha(manifest.read_bytes())
        assert r['dictionary_sha256']==sha(keys.tobytes()) and r['dictionary_bytes']==1152*8
        assert r['parameter_bytes']==parameter_bytes and r['table_bytes']==table_bytes
        assert len(r['initial_model_sha256'])==len(r['final_model_sha256'])==64
        assert r['status']=='complete' and r['train_steps']==512 and r['train_tokens']==262144
        assert len(r['train_losses'])==512 and all(math.isfinite(x) and x>=0 for x in r['train_losses'])
        ss=np.random.default_rng(2026+r['seed']).integers(0,len(train)-64,size=(512,8),dtype=np.int64)
        assert r['train_starts_sha256']==sha(ss.tobytes())
        shape=[1536,1 if arm.startswith('row_') else 16];expected={'v':shape}
        scalar=8 if arm.endswith('adamw') else 0
        if scalar:expected['m']=[1536,16]
        table=sum(math.prod(v)*4 for v in expected.values())
        assert r['table_state_shapes']==expected and r['table_scalar_bytes']==scalar and r['table_optimizer_bytes']==table
        assert r['backbone_optimizer_bytes']==2*backbone_bytes+4*r['backbone_parameter_tensors']
        assert r['optimizer_bytes']==r['backbone_optimizer_bytes']+table
        assert r['causal_prefix_max_delta']<=1e-5
        for s,n in [('validation',64),('test',128)]:
            ev=r['eval'][s];assert ev['starts']==starts(len(arrays[s]),n) and len(set(ev['starts']))==n
            assert ev['tokens']==n*64 and len(ev['loss_sums'])==n and all(math.isfinite(x) and x>=0 for x in ev['loss_sums'])
            assert abs(sum(ev['loss_sums'])/ev['tokens']-ev['nll'])<=1e-10
        check_probe(r['probe'])
    rows={};repeats={}
    for seed in SEEDS:
        for arm in ARMS:
            r=json.loads((dest/f'{arm}-{seed}.json').read_text());assert r['arm']==arm and r['seed']==seed;check(r);rows[arm,seed]=r
        assert len({rows[a,seed]['initial_model_sha256'] for a in ARMS})==1
    for arm in ARMS[:2]:
        r=json.loads((dest/f'{arm}-repeat.json').read_text());assert r['arm']==arm and r['seed']==SEEDS[0];check(r);repeats[arm]=r
    exact=all(r['final_model_sha256']==rows[a,SEEDS[0]]['final_model_sha256'] and r['train_losses']==rows[a,SEEDS[0]]['train_losses'] and r['eval']==rows[a,SEEDS[0]]['eval'] for a,r in repeats.items())
    arms={}
    for a in ARMS:
        rs=[rows[a,s] for s in SEEDS];r=rs[0]
        arms[a]=dict(test_nll=statistics.mean(x['eval']['test']['nll'] for x in rs),validation_nll=statistics.mean(x['eval']['validation']['nll'] for x in rs),seed_nll={s:rows[a,s]['eval']['test']['nll'] for s in SEEDS},fit_s=statistics.mean(x['fit_s'] for x in rs),dictionary_s=statistics.mean(x['dictionary_s'] for x in rs),peak_rss_kib=statistics.mean(x['peak_rss_kib'] for x in rs),parameter_bytes=r['parameter_bytes'],dictionary_bytes=r['dictionary_bytes'],table_optimizer_bytes=r['table_optimizer_bytes'],optimizer_bytes=r['optimizer_bytes'])
    a,b=arms['row_adamw'],arms['adamw'];diff=[rows['row_adamw',s]['eval']['test']['nll']-rows['adamw',s]['eval']['test']['nll'] for s in SEEDS]
    gates=dict(mean_quality=a['test_nll']-b['test_nll']<=.02,seed_quality=sum(v<=.02 for v in diff)>=2,table_bytes=a['table_optimizer_bytes']<=.6*b['table_optimizer_bytes'],whole_bytes=a['optimizer_bytes']<b['optimizer_bytes'],time=a['fit_s']+a['dictionary_s']<=1.25*(b['fit_s']+b['dictionary_s']),repeat=exact)
    corruptions=[]
    for name in ('nll','window','shape','optimizer','digest','probe','causal','dictionary'):
        r=copy.deepcopy(rows['row_adamw',193])
        if name=='nll':r['eval']['test']['nll']+=1
        elif name=='window':r['eval']['test']['starts'][0]=-1
        elif name=='shape':r['table_state_shapes']['v']=[1536,16]
        elif name=='optimizer':r['optimizer_bytes']+=4
        elif name=='digest':r['train_starts_sha256']='0'*64
        elif name=='probe':r['probe']['row_adamw']['sequence'][0][0][0]+=1
        elif name=='causal':r['causal_prefix_max_delta']=1
        else:r['dictionary_sha256']='0'*64
        try:check(r)
        except AssertionError:corruptions.append(name)
    assert len(corruptions)==8
    out=dict(corpus=corpus,arms=arms,paired_row_adamw_vs_adamw=diff,gates=gates,passed=all(gates.values()),receipts_checked=14,corruptions_rejected=len(corruptions))
    (dest/'audit.json').write_text(json.dumps(out,indent=2)+'\n');print(corpus,out['gates'],{k:round(v['test_nll'],5) for k,v in arms.items()})
if __name__=='__main__':main()
