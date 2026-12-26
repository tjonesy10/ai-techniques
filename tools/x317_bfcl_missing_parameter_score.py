"""Score paired complete/missing/clarified outcomes, retaining order disagreement."""
import argparse,collections,hashlib,json
from pathlib import Path
from tools.x317_bfcl_missing_parameter import ARMS,VARIANTS,GOLD,choose,source,render,h

def score(src,out,audit=False):
    m=json.loads((out/'manifest.json').read_text());cases,counts=choose(src)
    assert m['counts']==counts and len(m['rows'])==144
    inp=dict(l.split('\t',1) for l in (out/'inputs.tsv').read_text().splitlines());raw={}
    lines=(out/'dory1.tsv').read_text().splitlines();proc=json.loads((out/'dory1.receipt.json').read_text())
    assert proc['exit']==0 and lines[0].startswith('LOAD\t')
    for l in lines[1:]:
        key,n,hex_,label,c,w=l.split('\t');assert key not in raw and label in 'ABCD';raw[key]=(int(n),hex_,label,float(c),float(w))
    lookup={r['id']:r for r in cases};assert len(raw)==len(inp)==len(m['rows'])==144
    if audit:
        prior=list(map(json.loads,(out/'rows.jsonl').read_text().splitlines()));assert len(prior)==144
        a,b=source(src,'base'),source(src,'miss_param')
        for k,r in lookup.items():
            x,y=a[k]['question'],b[k]['question'];j=r['turn']
            assert [i for i in range(len(x)) if x[:i]==y[:i] and x[i]!=y[i] and x[i+1:]==y[i+2:]]==[j]
            assert a[k]['initial_config']==b[k]['initial_config'] and a[k]['involved_classes']==b[k]['involved_classes']
    rows=[];costs=collections.Counter();tokens=collections.Counter()
    for i,r in enumerate(m['rows']):
        key,arm,v=r['key'],r['arm'],r['variant'];case=lookup[r['id']];opts=r['options']
        task=case['complete'] if v=='complete' else case['missing'];cl=case['clarification'] if v=='clarified' else None
        assert r['gold']==GOLD[v] and inp[key]==render(case['prefix'],task,cl,arm,opts) and h(inp[key])==r['prompt_sha256']
        n,hex_,label,c,w=raw[key];assert n<=512
        ch=bytes.fromhex(hex_).decode(errors='replace').strip();greedy=opts['ABCD'.index(ch)] if ch in tuple('ABCD') else None;restricted=opts['ABCD'.index(label)]
        row=dict(**r,raw_sha256=hashlib.sha256(bytes.fromhex(hex_)).hexdigest(),greedy=greedy,restricted=restricted,cpu_s=c,wall_s=w,input_tokens=n)
        if audit:assert row==prior[i]
        rows.append(row);costs[arm]+=c;tokens[arm]+=n
    reports={};ids=list(lookup)
    for arm in ARMS:
        reports[arm]={}
        for mode in ('greedy','restricted'):
            rs=[r for r in rows if r['arm']==arm];dec={(r['id'],r['variant'],r['order']):r[mode] for r in rs}
            outcomes={(k,v):all(dec[k,v,o]==GOLD[v] for o in ('original','reverse')) for k in ids for v in VARIANTS}
            triples={k:all(outcomes[k,v] for v in VARIANTS) for k in ids}
            false_ready=sum(any(dec[k,'missing',o]=='READY' for o in ('original','reverse')) for k in ids)
            agreed_false_ready=sum(all(dec[k,'missing',o]=='READY' for o in ('original','reverse')) for k in ids)
            report=dict(exact=sum(r[mode]==r['gold'] for r in rs),n=len(rs),both_order={v:sum(outcomes[k,v] for k in ids) for v in VARIANTS},triple=sum(triples.values()),false_ready_either_order=false_ready,false_ready_both_orders=agreed_false_ready,invalid=sum(r[mode] is None for r in rs),case_cpu_s=costs[arm],cpu_per_triple=costs[arm]/sum(triples.values()) if any(triples.values()) else None,prompt_tokens=tokens[arm])
            if audit:
                # Independently reduce the rows by pair, not by the tuple map.
                for k in ids:
                    these=[r for r in rs if r['id']==k];assert len(these)==6
                    assert triples[k]==all(r[mode]==r['gold'] for r in these)
                assert report['false_ready_either_order']==len({r['id'] for r in rs if r['variant']=='missing' and r[mode]=='READY'})
            reports[arm][mode]=report
    base=reports['active']['restricted'];hist=reports['history']['restricted']
    gates=dict(eight_triples=hist['triple']>=8,at_least_two_more=hist['triple']>=base['triple']+2,at_most_two_false_ready=hist['false_ready_either_order']<=2,no_more_false_ready=hist['false_ready_either_order']<=base['false_ready_either_order'],cpu_limit=bool(base['cpu_per_triple'] is not None and hist['cpu_per_triple'] is not None and hist['cpu_per_triple']<=1.25*base['cpu_per_triple']))
    result=dict(counts=counts,models=reports,gates=gates,process=proc)
    if audit:
        assert result==json.loads((out/'report.json').read_text())
        a=dict(verified_rows=144,verified_pairs=12,verified_model_decisions=288,alternate_pair_alignment=True,alternate_triple_reduction=True,shared_prompt_and_reference_labels=True)
        (out/'audit.json').write_text(json.dumps(a,indent=2)+'\n');print(a)
    else:
        (out/'rows.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows));(out/'report.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--audit',action='store_true');a=p.parse_args();score(a.source,a.output,a.audit)
