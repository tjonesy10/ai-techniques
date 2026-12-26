"""Independent source-label, choice decoding and scope-policy check."""
import argparse,json,hashlib,re
from pathlib import Path
def audit(source,out,backend="inkling3"):
    assert hashlib.sha256(source.read_bytes()).hexdigest()=='0d3155c5495399836b5b1f1cc4eb6d5d50efa16b2734af50a016a158e9dd79bb'
    src={}
    for r in json.loads(source.read_bytes()):
        key=hashlib.sha256((r['file']+'|'+str(r['id'])).encode()).hexdigest()
        src[key]=(re.match(r'API-Request: \[([A-Za-z_][A-Za-z0-9_]*)\(',r['expected_output'].strip()).group(1),hashlib.sha256(r['file'].encode()).hexdigest(),sum(l.startswith('User: ') for l in r['input'].splitlines()))
    rs=[json.loads(x) for x in (out/'rows.jsonl').read_text().splitlines()]
    manifest=json.loads((out/'manifest.json').read_text())['rows'];assert len(rs)==len(manifest)==96
    raw={l.split('\t')[0]:l.split('\t')[3] for l in (out/(backend+'.tsv')).read_text().splitlines()[1:]};assert len(raw)==96
    groups={}
    for x,m in zip(rs,manifest):
        assert all(x[k]==v for k,v in m.items())
        key=x['key'].split('|')[0];target,group,turns=src[key]
        assert x['group']==group and x['user_turns']==turns
        assert x['expected']==(target if x['arm']=='present' else None)
        assert (target in x['choices'])==(x['arm']=='present') and x['choices'].count(None)==1 and len(set(x['choices']))==4
        l=raw[x['key']];pred=x['choices'][ord(l)-65] if len(l)==1 and 'A'<=l<='D' else 'INVALID'
        assert x['selected']==pred
        groups.setdefault((key,x['scope'],x['arm']),[]).append(x)
    assert len({x['group'] for x in rs})==12 and len(groups)==48
    for pair in groups.values():assert len(pair)==2 and pair[0]['choices']==pair[1]['choices'][::-1]
    report=json.loads((out/'report.json').read_text())
    for scope in ('full','current','adaptive'):
        pairs=[p for (key,s,a),p in groups.items() if s==(('current' if src[key][2]==1 else 'full') if scope=='adaptive' else scope)]
        assert len(pairs)==24
        for field,name in [('selected','model'),('lexical','lexical')]:
            dest=report['variants'][scope][name]
            correct=[p for p in pairs if p[0][field]==p[1][field]==p[0]['expected']]
            result=dict(both_exact=len(correct),present_correct=sum(p[0]['arm']=='present' for p in correct),absent_held=sum(p[0]['arm']=='absent' for p in correct),
            false_absent=sum(x[field] is not None for p in pairs if p[0]['arm']=='absent' for x in p),
            wrong_agreed=sum(p[0][field]==p[1][field]!=p[0]['expected'] for p in pairs))
            assert all(dest[k]==v for k,v in result.items())
    a=dict(verified_readouts=96,source_dialogues=12,verified_scope_pairs=72,corruption_controls=0)
    (out/'audit.json').write_text(json.dumps(a,indent=2)+'\n');print(a)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.source,a.output)
