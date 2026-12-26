"""Derive separately scoped X166 comparisons from both corpus audits."""
import argparse,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1];P=ROOT/'data/frontier_points.jsonl'
def rows():
    out=[]
    for corpus in ('wiki','shakespeare'):
        r=json.loads((ROOT/f'runs/X166-heldout-001/{corpus}/audit.json').read_text())
        for arm,v in r['arms'].items():
            metrics=[
                ('storage','parameter_plus_dictionary_bytes',v['parameter_bytes']+v['dictionary_bytes'],'bytes','learned parameter and dictionary storage only, not optimizer/resident memory'),
                ('fit','mean_fit_and_dictionary_seconds',v['fit_s']+v['dictionary_s'],'seconds','local shared CPU fit plus dictionary construction, excludes source/tokenizer preparation, load and scoring'),
                ('forward','mean_seed_batch1_forward_median_seconds',v['batch1_median_s'],'seconds','mean of seed medians of 64 full-context batch-one forwards, not KV-cached decode')]
            for axis,m,c,u,boundary in metrics:
                out.append(dict(id=f'FP-X166-{corpus}-{axis}-{arm}',family=f'x166-{corpus}-{axis}',experiment_id='X166',run_id='RUN-X166-heldout-001',label=arm,quality_metric='heldout_next_subword_nll',quality_value=v['test_nll'],quality_direction='lower',cost_metric=m,cost_value=c,cost_unit=u,cost_kind='measured',boundary=f'X166 {corpus}, identical new 8192 disjoint held-out tokens per model, paired seeds 163/179/191; {boundary}'))
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');a=p.parse_args()
    existing=[json.loads(l) for l in P.read_text().splitlines()];r=rows();ids={x['id'] for x in r}
    if a.write:P.write_text(''.join(json.dumps(x)+'\n' for x in existing if x['id'] not in ids)+''.join(json.dumps(x)+'\n' for x in r))
    else:
        index={x['id']:x for x in existing};assert all(index[x['id']]==x for x in r)
    print(len(r),'matched X166 points')
if __name__=='__main__':main()
