"""Matched Dory run and fixed comparison against archived Inkling X303."""
import argparse, hashlib, json, time
from pathlib import Path
from tools.x303_api_bank_probe import MANIFEST, ROOT, prepare, run, score
from tools.x303_api_bank_audit import audit

INK=ROOT/'runs/X303-heldout-001'
def read_rows(p):
    return {r['key']:r for r in map(json.loads,(p/'rows.jsonl').read_text().splitlines())}

def paired(out):
    d,i=read_rows(out),read_rows(INK)
    assert d.keys()==i.keys() and len(d)==96
    groups={}
    for k,r in d.items():
        ir=i[k]
        assert all(r[f]==ir[f] for f in ('choices','expected','scope','arm','lexical','user_turns','group','prompt_sha256'))
        groups.setdefault((k.split('|')[0],r['scope'],r['arm']),[]).append((r,ir))
    result={}
    for scope in ('full','current','adaptive'):
        g=[p for (_,s,_),p in groups.items() if s==(('current' if p[0][0]['user_turns']==1 else 'full') if scope=='adaptive' else scope)]
        assert len(g)==24 and all(len(p)==2 for p in g)
        def release(p,who):
            vals=[r['selected'] for pair in p for n,r in enumerate(pair) if who=='both' or n==(0 if who=='dory' else 1)]
            if len(set(vals))==1 and vals[0] not in ('INVALID',None):return vals[0]
            return None
        rows={}
        for who in ('dory','inkling','both'):
            cpu=sum(r['cpu_s'] for p in g for pair in p for n,r in enumerate(pair) if who=='both' or n==(0 if who=='dory' else 1))
            labels=[(p[0][0]['expected'],release(p,who)) for p in g]
            correct=sum(e is not None and a==e for e,a in labels)
            wrong=sum(a is not None and a!=e for e,a in labels)
            rows[who]=dict(correct_present_releases=correct,wrong_releases=wrong,held=sum(a is None for _,a in labels),
                           absent_held=sum(a is None and e is None for e,a in labels),cpu_s=cpu,cpu_per_correct_release=cpu/correct if correct else None)
        result[scope]=rows
    (out/'paired.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--workspace',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    prepare(a.source,a.output)
    assert hashlib.sha256((a.output/'manifest.json').read_bytes()).hexdigest()==MANIFEST
    assert (a.output/'manifest.json').read_bytes()==(ROOT/'benchmarks/api-bank-routing/manifest.json').read_bytes()
    assert run(a.workspace,a.output,'dory1')==0
    score(a.source,a.output,'dory1')
    audit(a.source,a.output,'dory1')
    print(json.dumps(paired(a.output),indent=2))
