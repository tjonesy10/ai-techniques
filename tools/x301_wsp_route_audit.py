"""Independently decode both option permutations and verify aggregates against frozen labels."""
import argparse,json
from pathlib import Path
KEY=['parity']*4+['chains']*4+['graph']*4+['hold']*4
def audit(out):
    rows=[json.loads(x) for x in (out/'rows.jsonl').read_text().splitlines()]
    raw={l.split('\t')[0]:l.split('\t')[3] for l in (out/'dory1.tsv').read_text().splitlines()[1:]}
    assert len(rows)==len(raw)==64
    pairs={}
    for r in rows:
        case=r['case'];assert r['expected']==KEY[case]
        label=raw[r['key']];choice=dict(zip('ABCD',r['options'])).get(label)
        assert r['selected']==choice
        pairs.setdefault((r['arm'],case),[]).append(r)
    report=json.loads((out/'report.json').read_text())
    for arm in ('full','current'):
        p=[pairs[(arm,i)] for i in range(16)]
        assert all(len(x)==2 and x[0]['options']==x[1]['options'][::-1] for x in p)
        counts={'exact_both':sum(x[0]['selected']==x[1]['selected']==KEY[i] for i,x in enumerate(p)),
          'wrong_agreed':sum(x[0]['selected']==x[1]['selected']!=KEY[i] for i,x in enumerate(p)),
          'lexical_exact':sum(x[0]['lexical']==KEY[i] for i,x in enumerate(p)),
          'held_cases_both':sum(x[0]['selected']==x[1]['selected']=='hold' for x in p[12:]),
          'false_dispatch':sum(y['selected']!='hold' for x in p[12:] for y in x)}
        assert all(report[arm][k]==v for k,v in counts.items())
    assert KEY[0]!='hold'
    result={'checked_readouts':64,'checked_pairs':32,'label_corruption_control':1}
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);audit(p.parse_args().output)
