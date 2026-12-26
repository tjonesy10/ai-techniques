"""Independent corpus-specific receipt accounting and new fingerprint mapping census."""
import collections,copy,hashlib,json,pathlib,statistics,sys
import numpy as np
from . import x160_audit as audit
from .x165_prepare import PIN as SHAKESPEARE
WIKI=audit.PIN.copy()
ARMS=('separate','shared_1536','reserved1152','strong_1536','dual_1536')
SEEDS=(163,179,191)
ORIGINAL=audit.collision_check
def starts(total,n):
    prior=set(np.random.default_rng(20261229).choice(total,n,replace=False).tolist())
    pool=np.array([i for i in range(total) if i not in prior],dtype=np.int64)
    out=np.random.default_rng(20261230).choice(pool,n,replace=False)
    assert not (set(out.tolist())&prior)
    return out*64
def scalar(key,salt):
    z=(int(key)^salt)%2**32
    z=((z^(z//65536))*2146121005)%2**32
    z=((z^(z//32768))*295559667)%2**32
    return z^(z//65536)
def census(split,indices,rows,keys,arm):
    if arm not in ('strong_1536','dual_1536'):return ORIGINAL(split,indices,rows,keys)
    counts=collections.Counter()
    for i in np.asarray(indices).ravel():
        t=audit.DATA[split][i:i+64].tolist()
        counts.update(a*1024+b for a,b in zip([1024]+t[:-1],t))
    first={k:scalar(k,0x51633e2d)%(768 if arm=='dual_1536' else 1536) for k in counts}
    second={k:768+scalar(k,0x9e3779b9)%768 for k in counts} if arm=='dual_1536' else None
    def bucket(mapping):
        groups=collections.defaultdict(list)
        for k,v in mapping.items():groups[v].append(k)
        collisions=[k for g in groups.values() if len(g)>1 for k in g]
        return len(groups),len(collisions),sum(counts[k] for k in collisions)
    mapping={k:(first[k],second[k]) for k in counts} if second else first
    occupied,n,occ=bucket(mapping)
    result=dict(observed_distinct=len(counts),occupied=occupied,colliding_keys=n,colliding_occurrences=occ,occurrences=sum(counts.values()),reserved_observed=0,reserved_colliding=0)
    if second:result.update(component1_colliding_occurrences=bucket(first)[2],component2_colliding_occurrences=bucket(second)[2])
    return result
def main():
    corpus=sys.argv[1];raw=pathlib.Path(sys.argv[2]);root=pathlib.Path(sys.argv[3]);prior=pathlib.Path(sys.argv[4]);d=pathlib.Path(sys.argv[5])
    audit.PIN=WIKI if corpus=='wiki' else SHAKESPEARE;audit.ARMS=ARMS;audit.SEEDS=SEEDS;audit.evaluation_starts=starts
    lens=audit.lengths(raw,root,prior/'tokenizer-a.json',prior/'tokenizer-b.json')
    manifest_sha=hashlib.sha256((prior/'tokenizer-a.json').read_bytes()).hexdigest()
    def check(r):
        audit.collision_check=lambda split,idx,rows,keys:census(split,idx,rows,keys,r['arm'])
        assert r['derived_manifest_sha256']==manifest_sha
        audit.check(r,lens)
    main={};repeat={}
    for s in SEEDS:
        for arm in ARMS:
            r=json.loads((d/f'{arm}-{s}.json').read_text());assert r['arm']==arm and r['seed']==s;check(r);main[arm,s]=r
    for s in SEEDS:
        assert len({main[a,s]['initial_backbone_sha256'] for a in ARMS})==1
    for arm in ('shared_1536','reserved1152'):
        r=json.loads((d/f'{arm}-repeat.json').read_text());check(r);repeat[arm]=r
    assert all(r['status']=='complete' for r in list(main.values())+list(repeat.values()))
    exact_repeat=all(r['final_model_sha256']==main[a,SEEDS[0]]['final_model_sha256'] and r['train_starts_sha256']==main[a,SEEDS[0]]['train_starts_sha256'] and all(r['eval'][s]['loss_sums']==main[a,SEEDS[0]]['eval'][s]['loss_sums'] for s in ('validation','test')) for a,r in repeat.items())
    arms={}
    for a in ARMS:
        vals=[main[a,s] for s in SEEDS];first=vals[0]
        obj=dict(seeds=3,test_nll=statistics.mean(r['eval']['test']['nll'] for r in vals),val_nll=statistics.mean(r['eval']['validation']['nll'] for r in vals),seed_nll={s:main[a,s]['eval']['test']['nll'] for s in SEEDS},parameter_bytes=first['parameter_bytes'],dictionary_bytes=first['dictionary_bytes'],table_bytes=first['table_bytes'],optimizer_bytes=first['optimizer_bytes'],fit_s=statistics.mean(r['fit_s'] for r in vals),dictionary_s=statistics.mean(r['dictionary_s'] for r in vals),peak_rss_kib=statistics.mean(r['peak_rss_kib'] for r in vals),batch1_median_s=statistics.mean(r['batch1_median_s'] for r in vals),test_colliding_occurrence_fraction=statistics.mean(r['collisions']['test']['colliding_occurrences']/r['collisions']['test']['occurrences'] for r in vals))
        if a=='dual_1536':
            for key in ('component1','component2'):obj[key+'_colliding_fraction']=statistics.mean(r['collisions']['test'][key+'_colliding_occurrences']/r['collisions']['test']['occurrences'] for r in vals)
        arms[a]=obj
    p,b,sep=(arms[a] for a in ('reserved1152','shared_1536','separate'))
    differences={a:[main[a,s]['eval']['test']['nll']-main['shared_1536',s]['eval']['test']['nll'] for s in SEEDS] for a in ARMS if a!='shared_1536'}
    vs_sep=[main['reserved1152',s]['eval']['test']['nll']-main['separate',s]['eval']['test']['nll'] for s in SEEDS]
    gates=dict(improvement=b['test_nll']-p['test_nll']>=.005,seeds=sum(v<0 for v in differences['reserved1152'])>=2,noninferior=p['test_nll']-sep['test_nll']<=.02,noninferior_seeds=sum(v<=.02 for v in vs_sep)>=2,storage=p['parameter_bytes']+p['dictionary_bytes']<=.95*sep['parameter_bytes'],same_table=p['table_bytes']==b['table_bytes'],time=p['fit_s']+p['dictionary_s']<=1.25*b['fit_s'],repeat=exact_repeat)
    corruptions=[]
    r0=main['dual_1536',SEEDS[0]]
    for k in ('nll','window','digest','table','optimizer','causal','overlap','initial_causal','dict','component'):
        r=copy.deepcopy(r0)
        if k=='nll':r['eval']['test']['nll']+=1
        elif k=='window':r['eval']['test']['starts'][0]=-1
        elif k=='digest':r['train_starts_sha256']='0'*64
        elif k=='table':r['table_bytes']+=4
        elif k=='optimizer':r['optimizer_bytes']+=4
        elif k=='causal':r['causal_prefix_max_delta']=1
        elif k=='overlap':r['eval']['test']['starts'][1]=r['eval']['test']['starts'][0]
        elif k=='initial_causal':r['initial_causal_prefix_max_delta']=1
        elif k=='dict':r['dictionary_sha256']='f'*64
        elif k=='component':r['collisions']['test']['component1_colliding_occurrences']+=1
        try:check(r)
        except AssertionError:corruptions.append(k)
    assert len(corruptions)==10
    result=dict(corpus=corpus,arms=arms,paired_vs_shared=differences,primary_vs_separate=vs_sep,gates=gates,passed=all(gates.values()),receipts_checked=17,corruptions_rejected=len(corruptions))
    (d/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
