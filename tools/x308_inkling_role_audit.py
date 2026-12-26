"""Audit 48 matched Inkling reads and seven offline policy decisions per group."""
import argparse,collections,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def audit(out):
    manifest=json.loads((out/'manifest.json').read_text())
    raw={l.split('\t')[0]:l.split('\t')[1:] for l in (out/'inkling3.tsv').read_text().splitlines()[1:]}
    rows=list(map(json.loads,(out/'rows.jsonl').read_text().splitlines()))
    frozen={r['key']:r for r in json.loads((ROOT/'benchmarks/api-bank-role-binding/manifest.json').read_text())['rows'] if r['mode']=='schema'}
    base={r['key']:r for r in map(json.loads,(ROOT/'runs/X306-heldout-001/policy-rows.jsonl').read_text().splitlines())}
    assert len(rows)==len(raw)==len(frozen)==len(manifest['rows'])==48
    groups=collections.defaultdict(list)
    for r,m in zip(rows,manifest['rows']):
        assert all(r[k]==v for k,v in m.items()) and m==frozen[r['key']]
        n,_,label,c,w=raw[r['key']]
        s=r['choices'][ord(label)-65] if len(label)==1 and label in 'ABCD' else 'INVALID'
        assert r['selected']==s and r['tokens']==int(n) and r['cpu_s']==float(c) and r['wall_s']==float(w)
        groups[r['source_key']].append(r)
    policy={r['key']:r for r in map(json.loads,(out/'policy-rows.jsonl').read_text().splitlines())};assert len(policy)==len(groups)==len(base)==24
    report=json.loads((out/'report.json').read_text());totals=collections.defaultdict(lambda:[0,0,0,0.,0])
    for key,p in policy.items():
        g=groups[key];assert g[0]['choices']==g[1]['choices'][::-1]
        i=g[0]['selected'] if g[0]['selected']==g[1]['selected'] and g[0]['selected'] in ('gold','swap') else None
        a=base[key]['anchor'];d=base[key]['schema'];assert (p['anchor'],p['dory_model'],p['inkling_model'])==(a,d,i) and a==manifest['anchors'][key]
        ic=sum(r['cpu_s'] for r in g);dc=base[key]['schema_cpu_s'];it=sum(r['tokens'] for r in g);dt=base[key]['schema_tokens']
        for mode,chain in [('anchor',[a]),('inkling',[i]),('fallback',[a,i]),('dory_fallback',[a,d]),('dory_then_inkling',[a,d,i]),('inkling_then_dory',[a,i,d]),('consensus',[a,d if d==i else None])]:
            selected=next((s for s in chain if s is not None),None);assert selected==p[mode]
            if mode=='inkling':cost,tok=ic,it
            elif a is not None or mode=='anchor':cost,tok=0.,0
            elif mode=='fallback':cost,tok=ic,it
            elif mode=='dory_fallback':cost,tok=dc,dt
            elif mode=='dory_then_inkling':cost,tok=dc+(ic if d is None else 0),dt+(it if d is None else 0)
            elif mode=='inkling_then_dory':cost,tok=ic+(dc if i is None else 0),it+(dt if i is None else 0)
            else:cost,tok=ic+dc,it+dt
            assert abs(p['costs'][mode]-cost)<1e-7 and p['tokens_by_mode'][mode]==tok
            v=totals[mode];v[0]+=selected=='gold';v[1]+=selected=='swap';v[2]+=selected is None;v[3]+=cost;v[4]+=tok
    for mode,v in totals.items():
        m=report['policies'][mode];assert v[:3]==[m['correct'],m['wrong'],m['held']] and v[4]==m['tokens']
        cost=v[3]+(report['anchor_cpu_s'] if mode!='inkling' else 0)
        assert abs(cost-m['cpu_s'])<1e-6
    result=dict(verified_forward_readouts=48,verified_groups=24,verified_policy_decisions=168)
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.output)
