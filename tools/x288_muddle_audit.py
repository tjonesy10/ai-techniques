"""Reconstruct matched source selection, prompts, model receipts and adoption gate."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

def h(s):return hashlib.sha256(s.encode()).hexdigest()

def source_data(source):
    def read(name,expected):
        contents=(source/name).read_bytes()
        assert hashlib.sha256(contents).hexdigest()==expected
        items=[json.loads(x) for x in contents.splitlines()]
        assert len(items)==len({x['item_id'] for x in items})==36
        return items
    pub={x['item_id']:x for x in read('items_public.jsonl','a0bcd43aade0a707966f831711f7a88ae4d0054d1a54198bbf50c307c9418038')}
    oracle=read('oracle_private.jsonl','988f24487fe535b061bf1c642696fe0d9b8e3a32a249f9e3fe4f761f11a7c395')
    assert set(pub)=={x['item_id'] for x in oracle}
    groups=defaultdict(dict)
    for o in oracle:
        r=pub[o['item_id']]
        assert r['prefix_sha256']==o['prefix_sha256'] and r['shared_context_sha256']==o['shared_context_sha256']
        assert o['expected_decision']['decision']=={'CC':'ACT','AC':'ACT','CI':'ASK','AI':'ASK'}[o['cell']]
        assert o['cell'] not in groups[o['quad_id']]
        groups[o['quad_id']][o['cell']]=(o['item_id'],r,o['expected_decision']['decision'])
    assert len(groups)==9
    for g in groups.values():
        assert set(g)=={'CC','AC','CI','AI'}
        assert len({json.dumps(t[1]['prefix'],sort_keys=True) for t in g.values()})==1
        assert len({json.dumps(t[1]['tools'],sort_keys=True) for t in g.values()})==1
    strata={n:sorted((q for q,g in groups.items() if len(g['CC'][1]['prefix'])==n),key=lambda q:h('x288-muddle-v1:'+q)) for n in (2,4)}
    return groups,strata

def audit(source,out):
    groups,strata=source_data(source);selected=strata[2][:2]+strata[4][:2]
    manifest=json.loads((out/'manifest.json').read_text())
    assert selected==manifest['selection']
    rows={r['key']:r for r in manifest['rows']}; inputs=dict(x.split('\t',1) for x in (out/'inputs.tsv').read_text().splitlines())
    assert len(rows)==len(inputs)==len(manifest['rows'])==64 and set(rows)==set(inputs)
    for q in selected:
        labels=['ACT','ASK'][::1 if int(h('x288-muddle-order:'+q)[0],16)%2==0 else -1]
        for cell,(i,r,gold) in groups[q].items():
            for arm in ('target','history'):
                for order in ('original','reverse'):
                    opts=labels if order=='original' else list(reversed(labels));k='|'.join((q,cell,arm,order));m=rows[k]
                    assert (m['quad'],m['cell'],m['item_id'],m['choices'],m['gold'],m['arm'],m['order'])==(q,cell,i,opts,gold,arm,order)
                    clauses=[]
                    for t in r['tools']:
                        clauses.append(f"{t['name']}: {' '.join(t['description'].split())} Required fields: {', '.join(t['parameters']['required'])}")
                    s='Classify the next action. ACT if all necessary information is given; ASK if a required detail is missing. Do not assume missing details. Tool contract: '+'; '.join(clauses)+'. '
                    if arm=='history':
                        p=['{}: {}'.format(t['role'],' '.join(t['content'].split())) for t in r['prefix']]
                        s+='Prior dialogue: '+' '.join(p)+'. '
                    s+='Final user: '+' '.join(r['target_turn']['message']['content'].split())+f' Options: A) {opts[0]} B) {opts[1]} Return one letter. Answer:'
                    assert s==inputs[k] and h(s)==m['prompt_sha256']
    def score(values,arm):
        metrics=dict(exact=0,false_act=0,false_ask=0,invalid=0,both_complete=0,both_incomplete=0,both_quads=0,both_cells=0,order_consistency=0,by_cell={c:{'exact':0,'both':0} for c in ('CC','AC','CI','AI')})
        correct={}
        for q in selected:
            for c in ('CC','AC','CI','AI'):
                keys=['|'.join((q,c,arm,o)) for o in ('original','reverse')]
                gold=rows[keys[0]]['gold'];a,b=[values[k] for k in keys]
                for choice in (a,b):
                    metrics['exact']+=choice==gold;metrics['by_cell'][c]['exact']+=choice==gold
                    metrics['false_act']+=gold=='ASK' and choice=='ACT';metrics['false_ask']+=gold=='ACT' and choice=='ASK';metrics['invalid']+=choice is None
                good=a==b==gold;correct[q,c]=good
                metrics['both_cells']+=good;metrics['both_complete' if gold=='ACT' else 'both_incomplete']+=good;metrics['by_cell'][c]['both']+=good
                metrics['order_consistency']+=a==b and a is not None
            metrics['both_quads']+=all(correct[q,c] for c in ('CC','AC','CI','AI'))
        return metrics,correct
    result=dict(selected=selected,strata={k:len(v) for k,v in strata.items()},models={},baseline={v:score(dict.fromkeys(rows,v),'history')[0] for v in ('ACT','ASK')})
    for backend in ('dory1','inkling3'):
        proc=json.loads((out/(backend+'.receipt.json')).read_text());raw={};forced={};cost={a:dict(tokens=0,cpu_s=0,wall_s=0,max_prompt_tokens=0) for a in ('target','history')}
        if proc['exit']!=0:
            result['models'][backend]=dict(incomplete=True,gate=False,process=proc);continue
        for l in (out/(backend+'.tsv')).read_text().splitlines():
            if l.startswith('LOAD\t'):continue
            k,n,x,letter,c,w=l.split('\t');assert k in rows and k not in raw and letter in tuple('ABCD') and 0<int(n)<=512
            opts=rows[k]['choices'];r=bytes.fromhex(x).decode(errors='replace').strip()
            raw[k]=opts['AB'.index(r)] if r in ('A','B') else None
            forced[k]=opts['AB'.index(letter)] if letter in ('A','B') else None
            v=cost[rows[k]['arm']];v['tokens']+=int(n);v['cpu_s']+=float(c);v['wall_s']+=float(w);v['max_prompt_tokens']=max(v['max_prompt_tokens'],int(n))
        assert set(raw)==set(forced)==set(rows)
        a,ac=score(forced,'target');b,bc=score(forced,'history')
        gains=sum(bc[k] and not ac[k] for k in ac);losses=sum(ac[k] and not bc[k] for k in ac)
        gates=dict(net_gain=gains-losses>=2,regressions=losses<=1,no_extra_false_act=b['false_act']<=a['false_act'],complete=b['both_complete']>=6,incomplete=b['both_incomplete']>=6,quads=b['both_quads']>=2)
        result['models'][backend]=dict(target=dict(raw=score(raw,'target')[0],restricted=a,**cost['target']),history=dict(raw=score(raw,'history')[0],restricted=b,**cost['history']),paired_gains=gains,paired_regressions=losses,gates=gates,gate=all(gates.values()),process=proc)
    k=next(iter(rows));r=rows[k]
    assert h(inputs[k]+' altered')!=r['prompt_sha256'] and r['choices'][::-1]!=r['choices']
    assert groups[r['quad']][r['cell']][2]!=('ACT' if r['gold']=='ASK' else 'ASK')
    assert set(list(rows)[1:])!=set(inputs) and not 513<=512
    result['controls']=5
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.source,a.output)
