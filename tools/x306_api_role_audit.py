"""Independently verify source annotation and opposite order readout/policy receipts."""
import argparse,ast,collections,hashlib,json
from pathlib import Path
from tools.api_bank_route_fixture import h,PIN
def digest(v):return h(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')))
def audit(source,out):
    assert hashlib.sha256(source.read_bytes()).hexdigest()==PIN
    original={h(r['file']+'|'+str(r['id'])):r for r in json.loads(source.read_text())}
    raw={l.split('\t')[0]:l.split('\t')[3] for l in (out/'dory1.tsv').read_text().splitlines()[1:]}
    ms=json.loads((out/'manifest.json').read_text())['rows']
    rows=list(map(json.loads,(out/'rows.jsonl').read_text().splitlines()))
    assert len(ms)==len(rows)==len(raw)==96
    groups=collections.defaultdict(dict)
    for m,r in zip(ms,rows):
        assert all(r[k]==v for k,v in m.items())
        src=original[r['source_key']];assert h(src['file'])==r['group'] and r['expected']=='gold'
        call=ast.parse(src['expected_output'].strip().removeprefix('API-Request: '),mode='eval').body.elts[0]
        gold={k.arg:ast.literal_eval(k.value) for k in call.keywords};a,b=r['fields'];assert type(gold[a]) is type(gold[b]) and gold[a]!=gold[b]
        swap=dict(gold);swap[a],swap[b]=swap[b],swap[a]
        assert digest(gold)==r['gold_digest'] and digest(swap)==r['swap_digest']
        assert set(r['choices'])=={'gold','swap','both','neither'}
        l=raw[r['key']];selected=r['choices'][ord(l)-65] if len(l)==1 and l in 'ABCD' else 'INVALID';assert selected==r['selected']
        groups[r['source_key'],r['mode']][r['order']]=r
    from tools.x306_api_role_probe import ROOT
    x305={(r['key'],r['mutation']):r for r in map(json.loads,(ROOT/'runs/X305-heldout-001/rows.jsonl').read_text().splitlines())}
    policies=list(map(json.loads,(out/'policy-rows.jsonl').read_text().splitlines()))
    assert len(policies)==24 and len(groups)==48
    for p in policies:
        key=p['key'];a=x305[key,'gold']['predictions']['anchored_users'];b=x305[key,'swap']['predictions']['anchored_users']
        assert (p['anchor_gold'],p['anchor_swap'])==(a,b)
        assert p['anchor']==('gold' if a and not b else 'swap' if b and not a else None)
        for mode in ('direct','schema'):
            g=groups[key,mode];f,r=g['forward'],g['reverse']
            assert f['choices']==r['choices'][::-1]
            sel=f['selected'] if f['selected']==r['selected'] and f['selected'] in ('gold','swap') else None
            assert p[mode]==sel
            assert abs(p[mode+'_cpu_s']-f['cpu_s']-r['cpu_s'])<1e-7
        assert p['fallback']==(p['anchor'] if p['anchor'] is not None else p['schema'])
    report=json.loads((out/'report.json').read_text())
    for mode in ('anchor','direct','schema','fallback'):
        c=collections.Counter(p[mode] for p in policies)
        r=report['policies'][mode]
        assert (r['correct'],r['wrong'],r['held'])==(c['gold'],c['swap'],c[None])
    res=dict(source_groups=24,verified_readouts=96,verified_scope_pairs=48,verified_policy_decisions=96)
    (out/'audit.json').write_text(json.dumps(res,indent=2)+'\n');print(res)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();audit(a.source,a.output)
