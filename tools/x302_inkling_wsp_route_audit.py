"""Separate reconstruction of all decoding and consensus policy counts."""
import argparse,json
from pathlib import Path
KEY=['parity']*4+['chains']*4+['graph']*4+['hold']*4
def audit(out):
    data=[json.loads(s) for s in (out/'rows.jsonl').read_text().splitlines()]
    assert len(data)==64 and len({r['key'] for r in data})==64
    paths={'dory':Path(__file__).resolve().parents[1]/'runs/X301-dev-001/dory1.tsv','inkling':out/'inkling3.tsv'}
    labels={b:{x.split('\t')[0]:x.split('\t')[3] for x in p.read_text().splitlines()[1:]} for b,p in paths.items()}
    for x in data:
        assert x['expected']==KEY[x['case']]
        for b in labels:
            l=labels[b][x['key']]
            expected=x['options'][ord(l)-65] if len(l)==1 and 'A'<=l<='D' else None
            assert x[b]['route']==expected and x[b]['letter']==l
    report=json.loads((out/'report.json').read_text())
    for arm in ('full','current'):
        pairs=[[r for r in data if r['case']==j and r['arm']==arm] for j in range(16)]
        counts={p:[0,0,0] for p in ('lexical','dory_agree','inkling_agree','both_agree','lexical_dory','lexical_inkling')}
        ink=0;w=0;held=0;false=0
        for j,(a,b) in enumerate(pairs):
            assert a['options']==list(reversed(b['options']))
            ds={a['dory']['route'],b['dory']['route']};ins={a['inkling']['route'],b['inkling']['route']}
            lex=a['lexical'];assert lex==b['lexical']
            options={'lexical':{lex},'dory_agree':ds,'inkling_agree':ins,'both_agree':ds|ins,'lexical_dory':{lex}|ds,'lexical_inkling':{lex}|ins}
            for name,choices in options.items():
                selected='hold'
                for candidate in ('parity','chains','graph'):
                    if choices=={candidate}:selected=candidate
                assert selected==report['policies'][arm]['decisions'][j]['routes'][name]
                counts[name][0]+=int(selected==KEY[j] and selected!='hold')
                counts[name][1]+=int(selected!=KEY[j] and selected!='hold')
                counts[name][2]+=int(selected=='hold')
            ink+=int(ins=={KEY[j]});w+=int(len(ins)==1 and ins!={KEY[j]});held+=int(KEY[j]=='hold' and ins=={'hold'})
            false+=sum(r['inkling']['route']!='hold' for r in (a,b)) if KEY[j]=='hold' else 0
        assert all(report['inkling'][arm][k]==v for k,v in dict(exact_both=ink,wrong_agreed=w,held_cases_both=held,false_dispatch=false).items())
        for name,c in counts.items():
            r=report['policies'][arm]['metrics'][name];assert c==[r['correct_dispatch'],r['wrong_dispatch'],r['held']]
    result=dict(readouts=128,pairs=64,policy_decisions=192,independent_counts=True);(out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);audit(p.parse_args().output)
