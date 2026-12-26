"""Rebuild exact-scope, matched comparisons from X163–X165 archived results."""
import argparse,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
DEST=ROOT/'data/frontier_points.jsonl'
def read(p):return json.loads((ROOT/p).read_text())
def rows():
    out=[]
    def add(x,axis,arm,qm,q,d,cm,c,u,b):
        split='heldout' if x=='X165' else 'dev'
        out.append(dict(id=f'FP-{x}-{axis}-{arm}',family=f'{x.lower()}-{axis}',experiment_id=x,run_id=f'RUN-{x}-{split}-001',label=arm,quality_metric=qm,quality_value=q,quality_direction=d,cost_metric=cm,cost_value=c,cost_unit=u,cost_kind='measured',boundary=b))
    a=read('runs/X163-dev-001/audit.json')['metrics']
    t=read('runs/X163-dev-001/timing.json')['seconds']
    for arm,stats in a.items():
        add('X163','query-time',arm,'exact_intent_outcomes',sum(v['exact'] for v in stats.values()),'higher','first_query_loop_wall_seconds',t[arm],'seconds','X163 same 144 controlled synthetic prompts over 297 actual ledger rows, including correct abstentions; observed local CPU query loop excluding load, audit and CLI; wrong numeric releases separately reported')
    a=read('runs/X164-dev-001/audit.json')['metrics']
    t=read('runs/X164-dev-001/timing.json')['seconds']
    for arm in ('exact','point','dependency'):
        v=a[arm]
        add('X164','query-evals',arm,'correct_current_outcomes',v['correct'],'higher','grammar_evaluation_count',v['evaluations'],'evaluations','X164 same 144 controlled questions across six simulated source snapshots; actual grammar executions only, excludes index and cache work; stale releases separately reported')
        add('X164','query-time',arm,'correct_current_outcomes',v['correct'],'higher','first_policy_plus_shared_index_seconds',t[arm]+t['index'],'seconds','X164 same 864 controlled questions and simulated source snapshots, local wall time includes policy plus full shared index cost, excludes source update and separate delayed guard/evaluator; stale releases separately reported')
    a=read('runs/X165-heldout-001/audit.json')
    for arm,v in a['arms'].items():
        if v['seeds']!=3:continue
        add('X165','ngram-storage',arm,'heldout_next_subword_nll',v['test_nll'],'lower','parameter_plus_dictionary_bytes',v['parameter_bytes']+v['dictionary_bytes'],'bytes','X165 identical 8192 TinyShakespeare heldout tokens for each of three paired seeds, model tensor and dictionary bytes only; not optimizer, resident memory or wall power')
        add('X165','ngram-fit',arm,'heldout_next_subword_nll',v['test_nll'],'lower','mean_fit_and_dictionary_seconds',v['fit_s']+v['dictionary_s'],'seconds','X165 identical 8192 TinyShakespeare heldout tokens for each of three paired seeds, mean CPU model fit plus dictionary construction; excludes source/tokenizer prep, loading and evaluation')
        add('X165','ngram-forward',arm,'heldout_next_subword_nll',v['test_nll'],'lower','mean_seed_batch1_forward_median_seconds',v['batch1_median_s'],'seconds','X165 identical 8192 TinyShakespeare heldout tokens for three paired seeds, seed mean median of 64 fixed full context batch-one forwards; not KV-cached decode or wall power')
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');args=p.parse_args()
    existing=[json.loads(l) for l in DEST.read_text().splitlines()];new=rows();ids={r['id'] for r in new}
    if args.write:DEST.write_text(''.join(json.dumps(r)+'\n' for r in existing if r['id'] not in ids)+''.join(json.dumps(r)+'\n' for r in new))
    else:
        index={r['id']:r for r in existing};assert all(index[r['id']]==r for r in new)
    print(len(new),'matched comparison records')
if __name__=='__main__':main()
