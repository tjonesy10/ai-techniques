"""Check selective receipts against frozen full manifest and X305/X306 decisions."""
import argparse,collections,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def audit(out):
    m=json.loads((out/'manifest.json').read_text());r=list(map(json.loads,(out/'rows.jsonl').read_text().splitlines()))
    raw={l.split('\t')[0]:l.split('\t')[3] for l in (out/'dory1.tsv').read_text().splitlines()[1:]}
    frozen={r['key']:r for r in json.loads((ROOT/'benchmarks/api-bank-role-binding/manifest.json').read_text())['rows']}
    base={r['key']:r for r in map(json.loads,(ROOT/'runs/X306-heldout-001/policy-rows.jsonl').read_text().splitlines())}
    decisions={r['key']:r for r in map(json.loads,(out/'decisions.jsonl').read_text().splitlines())}
    assert len(r)==len(raw)==len(m['rows'])==38
    assert len(decisions)==len(base)==len(m['anchors'])==24
    assert {x['key'] for x in r}=={k for k,v in frozen.items() if v['mode']=='schema' and base[v['source_key']]['anchor'] is None}
    groups=collections.defaultdict(list)
    for x,mr in zip(r,m['rows']):
        assert all(x[k]==v for k,v in mr.items()) and mr==frozen[x['key']]
        label=raw[x['key']];expected=x['choices'][ord(label)-65] if label in 'ABCD' and len(label)==1 else 'INVALID'
        assert x['selected']==expected
        groups[x['source_key']].append(expected)
    for key,p in decisions.items():
        a=base[key]['anchor'];assert a==p['anchor']==m['anchors'][key]
        if a is None:
            g=groups[key];assert len(g)==2
            sel=g[0] if g[0]==g[1] and g[0] in ('gold','swap') else None
        else:
            assert key not in groups;sel=a
        assert sel==p['actual'] and p['prior_replay']==base[key]['fallback']
    result=json.loads((out/'report.json').read_text());counts=collections.Counter(p['actual'] for p in decisions.values())
    assert (result['correct'],result['wrong'],result['held'])==(counts['gold'],counts['swap'],counts[None])
    audit={'verified_selected_forwards':len(r),'verified_decisions':len(decisions),'skipped_forwards':48-len(r)}
    (out/'audit.json').write_text(json.dumps(audit,indent=2)+'\n');print(audit)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.output)
