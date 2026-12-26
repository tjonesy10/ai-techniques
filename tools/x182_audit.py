"""Independent corpus/lookup census, receipts and gates (not a second neural fit)."""
import argparse,copy,hashlib,json,pathlib,math
import numpy as np
from . import x160_run as base
from .x165_prepare import PIN as SHAKESPEARE
from . import x182_run as run
def windows(length,n,corpus):
    if corpus=="shakespeare":return list(range(0,((length-1)//64)*64,64))
    v=list(range((length-1)//64))
    for seed in (20261229,20261230,20261301,20261302):
        gone=set(np.random.default_rng(seed).choice(v,n,replace=False).tolist());v=[i for i in v if i not in gone]
    return (np.random.default_rng(20261303).choice(v,n,replace=False)*64).tolist()
def source_census(data,seed):
    keys=base.select_keys(data['train'],1152);d={int(v):i for i,v in enumerate(keys)};starts=np.random.default_rng(2026+seed).integers(0,len(data['train'])-64,size=(run.STEPS,8),dtype=np.int64)
    counts=[];cumulative=[];seen=set()
    for row in starts:
        found=set()
        for ss in row:
            previous=base.VOCAB
            for token in data['train'][ss:ss+64]:
                t=int(token);key=previous*base.VOCAB+t;idx=d.get(key)
                if idx is None:idx=1152+(previous*65537+t*31337)%(run.ROWS-1152)
                found.add(idx);previous=t
        counts.append(len(found));seen.update(found);cumulative.append(len(seen))
    return keys,starts,counts,len(seen),cumulative
def validate(r,data,census,manifest,arm,seed):
    keys,starts,counts,unique,cumulative=census
    assert r['arm']==arm and r['seed']==seed and r['manifest_sha256']==base.sha(manifest.read_bytes()) and r['dictionary_sha256']==base.sha(keys.tobytes()) and r['train_starts_sha256']==base.sha(starts.tobytes())
    assert r['unique_counts']==counts and r['unique_access']==unique and r['train_steps']==run.STEPS and r['train_tokens']==run.STEPS*512 and len(r['train_losses'])==run.STEPS and all(math.isfinite(x) for x in r['train_losses'])
    assert r['table_parameter_bytes']==run.ROWS*16*4
    c=r['table_state']; assert c['active_rows']==unique
    if arm!="dense":
        cap=min(run.ROWS,max(256,2**math.ceil(math.log2(unique)))) if arm=="geom" else min(run.ROWS,((unique+1023)//1024)*1024)
        simple={k:v for k,v in c.items() if k not in ("growth_calls","growth_copy_bytes","growth_s")}
        prev=0;capacity=0;calls=0;copies=0
        for used in cumulative:
            if used>capacity:
                capacity=min(run.ROWS,max(256,capacity*2,2**math.ceil(math.log2(used)))) if arm=="geom" else min(run.ROWS,((used+1023)//1024)*1024)
                calls+=1;copies+=prev*72
            prev=used
        assert capacity==cap and c["growth_calls"]==calls and c["growth_copy_bytes"]==copies and c["growth_s"]>=0
        assert simple==dict(capacity=cap,active_rows=unique,slot_map_bytes=run.ROWS*4,m_bytes=cap*16*4,v_bytes=cap*4,last_bytes=cap*4)
    else:assert c==dict(capacity=run.ROWS,active_rows=unique,slot_map_bytes=0,m_bytes=run.ROWS*16*4,v_bytes=run.ROWS*4,last_bytes=0)
    assert r['table_optimizer_bytes']==sum(c[n] for n in ('slot_map_bytes','m_bytes','v_bytes','last_bytes'))+8 and r['whole_optimizer_bytes']==r['table_optimizer_bytes']+r['backbone_optimizer_bytes']
    if arm=='dense':assert r['gradient_bytes']==[run.ROWS*16*4]*run.STEPS and r['sparse_raw_gradient_bytes']==[None]*run.STEPS
    else:assert r['gradient_bytes']==[n*72 for n in counts] and r['sparse_raw_gradient_bytes']==[512*72]*run.STEPS
    for split,n in [('validation',64),('test',128)]:
        v=r['eval'][split];expected=windows(len(data[split]),n,r['corpus']);n=len(expected);assert v['starts']==expected and v['tokens']==n*64 and len(v['loss_sums'])==n and all(math.isfinite(x) for x in v['loss_sums']) and abs(v['nll']-math.fsum(v['loss_sums'])/(n*64))<1e-10
    assert r['causal_prefix_max_delta']<=1e-6 and max(r['probe'].values())<=2e-6
    assert all(r[k]>=0 and math.isfinite(r[k]) for k in ('fit_s','table_optimizer_s','flush_s','peak_rss_kib','scoring_s'))
def main():
    p=argparse.ArgumentParser();p.add_argument('wiki',type=pathlib.Path);p.add_argument('shakespeare',type=pathlib.Path);p.add_argument('root',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();ROOT=pathlib.Path(__file__).resolve().parents[1];results={};rejected=0
    for corpus,source,manifest in [('wiki',a.wiki,ROOT/'runs/X160-heldout-001/tokenizer-a.json'),('shakespeare',a.shakespeare,ROOT/'runs/X165-heldout-001/tokenizer-a.json')]:
        if corpus=='shakespeare':base.FILES=SHAKESPEARE
        data=base.source(source,manifest);rows={};diffs=[];corruptions=0
        for seed in run.SEEDS:
            census=source_census(data,seed)
            for arm in run.ARMS:
                r=json.loads((a.root/corpus/f'{arm}-{seed}.json').read_text());validate(r,data,census,manifest,arm,seed);rows[arm,seed]=r
                if seed==331:
                    rep=json.loads((a.root/corpus/f'{arm}-repeat.json').read_text());validate(rep,data,census,manifest,arm,seed)
                    for key in ('final_model_sha256','train_losses','eval','unique_counts','gradient_bytes','probe'):assert r[key]==rep[key]
                    assert {k:v for k,v in r['table_state'].items() if k!='growth_s'}=={k:v for k,v in rep['table_state'].items() if k!='growth_s'}
                if not corruptions:
                    for i in range(6):
                        x=copy.deepcopy(r)
                        if i==0:x['unique_counts'][0]+=1
                        elif i==1:x['dictionary_sha256']='x'
                        elif i==2:x['table_optimizer_bytes']+=4
                        elif i==3:x['gradient_bytes'][0]+=8
                        elif i==4:x['eval']['test']['nll']+=.1
                        else:x['probe']['max_final']=1
                        try:validate(x,data,census,manifest,arm,seed)
                        except AssertionError:corruptions+=1
                        else:raise AssertionError('corruption accepted')
            matched=[rows[arm,seed] for arm in run.ARMS];assert len({x['initial_model_sha256'] for x in matched})==1 and len({x['parameter_bytes'] for x in matched})==1
            d=rows['dense',seed];l=rows['block',seed];control=rows['geom',seed]
            diffs.append(dict(seed=seed,nll_delta=l['eval']['test']['nll']-d['eval']['test']['nll'],geometric_delta=control['eval']['test']['nll']-d['eval']['test']['nll'],state_ratio=l['table_optimizer_bytes']/d['table_optimizer_bytes'],whole_ratio=l['whole_optimizer_bytes']/d['whole_optimizer_bytes'],fit_ratio=l['fit_s']/d['fit_s'],geom_state_ratio=control["table_optimizer_bytes"]/d["table_optimizer_bytes"],geom_fit_ratio=control["fit_s"]/d["fit_s"],active_rows=l["unique_access"],block_growth_calls=l["table_state"]["growth_calls"],block_growth_copy_bytes=l["table_state"]["growth_copy_bytes"],nll_pass=l['eval']['test']['nll']<=d['eval']['test']['nll']+.02,state_pass=l['table_optimizer_bytes']<=.75*d['table_optimizer_bytes'] and l['whole_optimizer_bytes']<d['whole_optimizer_bytes']))
        means={arm:{'test_nll':float(np.mean([rows[arm,s]['eval']['test']['nll'] for s in run.SEEDS])),'fit_s':float(np.mean([rows[arm,s]['fit_s'] for s in run.SEEDS])),'table_state_bytes':float(np.mean([rows[arm,s]['table_optimizer_bytes'] for s in run.SEEDS])),'whole_optimizer_bytes':float(np.mean([rows[arm,s]['whole_optimizer_bytes'] for s in run.SEEDS])),'peak_rss_kib':float(np.mean([rows[arm,s]['peak_rss_kib'] for s in run.SEEDS])),'mean_coalesced_or_dense_grad_bytes':float(np.mean([np.mean(rows[arm,s]['gradient_bytes']) for s in run.SEEDS]))} for arm in run.ARMS}
        fit_pass=means['block']['fit_s']<=1.25*means['dense']['fit_s'];results[corpus]=dict(means=means,paired=diffs,fit_pass=fit_pass,gate_pass=fit_pass and all(x['nll_pass'] and x['state_pass'] for x in diffs),exact_repeats=3,corruptions_rejected=corruptions);assert corruptions==6;rejected+=corruptions
    result=dict(corpora=results,fits=18,training_predictions=18*run.STEPS*512,corruptions_rejected=rejected,gate_pass=all(x['gate_pass'] for x in results.values()));a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
