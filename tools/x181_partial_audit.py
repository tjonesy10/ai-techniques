"""Audit the completed WikiText portion of aborted X181 without changing the frozen runner or gate."""
import copy,json,pathlib,sys
from . import x181_run as run,x181_audit as a,x160_run as base
def main():
    source,root,out=map(pathlib.Path,sys.argv[1:])
    manifest=pathlib.Path('runs/X160-heldout-001/tokenizer-a.json');data=base.source(source,manifest)
    rows={};rejected=0
    for seed in run.SEEDS:
        census=a.source_census(data,seed)
        for arm in run.ARMS:
            r=json.loads((root/'wiki'/f'{arm}-{seed}.json').read_text());a.validate(r,data,census,manifest,arm,seed);rows[arm,seed]=r
            if seed==313:
                rep=json.loads((root/'wiki'/f'{arm}-repeat.json').read_text());a.validate(rep,data,census,manifest,arm,seed)
                for k in ('final_model_sha256','train_losses','eval','unique_counts','table_state','gradient_bytes','probe'):assert r[k]==rep[k]
                if arm=='lazy':
                    for path,value in [(('unique_access',),-1),(('dictionary_sha256',),'x'),(('table_optimizer_bytes',),0),(('gradient_bytes',0),0),(('eval','test','nll'),0),(('probe','max_final'),1)]:
                        x=copy.deepcopy(r);v=x
                        for k in path[:-1]:v=v[k]
                        v[path[-1]]=value
                        try:a.validate(x,data,census,manifest,arm,seed)
                        except AssertionError:rejected+=1
                        else:raise AssertionError('corruption accepted')
        assert len({rows[arm,seed]['initial_model_sha256'] for arm in run.ARMS})==1
    assert rejected==6
    pairs=[]
    for s in run.SEEDS:
        d=rows['dense',s];l=rows['lazy',s];c=rows['sparse_dense',s]
        pairs.append(dict(seed=s,unique=l['unique_access'],dense_nll=d['eval']['test']['nll'],lazy_nll=l['eval']['test']['nll'],control_nll=c['eval']['test']['nll'],state_ratio=l['table_optimizer_bytes']/d['table_optimizer_bytes'],whole_ratio=l['whole_optimizer_bytes']/d['whole_optimizer_bytes'],fit_ratio=l['fit_s']/d['fit_s'],grad_ratio=sum(l['gradient_bytes'])/sum(d['gradient_bytes']),state_gate=l['table_optimizer_bytes']<=.75*d['table_optimizer_bytes']))
    result=dict(status='aborted',corpus='wiki',fits=9,training_predictions=9*run.STEPS*512,corruptions_rejected=rejected,pairs=pairs,exact_repeats=3,full_gate=None,reason='TinyShakespeare fourth disjoint evaluation requires 128 test windows; only 5 remain after three prior 128-window draws; no Shakespeare scored receipt.')
    out.write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
