"""Derive matched, separately scoped X156–X159 frontier points from committed audits."""
import argparse,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
P=ROOT/'data/frontier_points.jsonl'
def rows():
    out=[]
    def add(x,f,name,qm,q,direction,cm,c,u,boundary):
        suffix=f.rsplit('-',1)[-1]
        split='dev' if x=='X157' else 'heldout'
        out.append(dict(id=f'FP-{x}-{suffix}-{name}',family=f,experiment_id=x,run_id=f'RUN-{x}-{split}-001',label=name,quality_metric=qm,quality_value=q,quality_direction=direction,cost_metric=cm,cost_value=c,cost_unit=u,cost_kind='measured',boundary=boundary))
    for x in ('X156','X158'):
        a=json.loads((ROOT/f'runs/{x}-heldout-001/audit.json').read_text())['arms']
        for arm,v in a.items():
            dictionary=v.get('dictionary_bytes',0);prep=v.get('dictionary_s',0)
            add(x,f'{x.lower()}-ngram-storage',arm,'heldout_next_byte_nll',v['test_nll'],'lower','parameter_plus_dictionary_bytes',v['parameter_bytes']+dictionary,'bytes',f'{x} same pinned 8192 heldout bytes and 3 paired seeds; actual model tensor and dictionary bytes only; not optimizer, inference resident memory or wall power')
            add(x,f'{x.lower()}-ngram-fit',arm,'heldout_next_byte_nll',v['test_nll'],'lower','mean_fit_and_dictionary_seconds',v['fit_s']+prep,'seconds',f'{x} same pinned 8192 heldout bytes and 3 paired seeds; observed CPU model fit plus dictionary construction only; excludes data loading and scoring; shared environment')
    a=json.loads((ROOT/'runs/X157-dev-001/audit.json').read_text())['results']
    for arm,v in a.items():
        add('X157','x157-evidence-reads',arm,'no_reply_correct_terminal_count',v.get('no_reply_completion',0),'higher','read_count',v['reads'],'reads','X157 identical 576 synthetic possible worlds without user reply; includes correct denials; read operations in supplied observation simulator, not real time or money')
    a=json.loads((ROOT/'runs/X159-heldout-001/audit.json').read_text())['results']
    for arm,v in a.items():
        add('X159','x159-source-candidates',arm,'exact_grounded_applicable_count',v['all']['exact'],'higher','candidate_span_count',v['all']['candidates'],'spans','X159 same fresh 512 SGD field cases, 384 applicable; privileged tool and field, source and value exact; candidate count is a measured work count, not elapsed time; missing-K wrong releases reported separately')
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');a=p.parse_args()
    existing=[json.loads(l) for l in P.read_text().splitlines() if l];new=rows();ids={x['id'] for x in new};index={x['id']:x for x in existing}
    if a.write:P.write_text(''.join(json.dumps(x)+'\n' for x in existing if x['id'] not in ids)+''.join(json.dumps(x)+'\n' for x in new))
    else:assert all(index[x['id']]==x for x in new)
    print(f'{len(new)} recent comparable points validated')
if __name__=='__main__':main()
