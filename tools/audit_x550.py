"""Independent raw JSON decision and coordinate recount of X550 receipts."""
import collections,csv,hashlib,json,sys
from pathlib import Path

def audit(source,run):
    with source.open(encoding='utf-8',newline='') as f:
        data={r['ID']:r for r in csv.DictReader(f,delimiter='\t')}
    records=[json.loads(x) for x in (run/'receipts.jsonl').read_text().splitlines()]
    summary=json.loads((run/'result.json').read_text())
    per=collections.defaultdict(collections.Counter);pairs=collections.defaultdict(list)
    seen=set()
    for a in records:
        i,view=a['id'].rsplit('-',1); view=int(view); r=data[i]; d=str(a['depth'])
        assert (d,i,view) not in seen;seen.add((d,i,view))
        assert hashlib.sha256(r['Text'].encode()).hexdigest()==a['source_sha256']
        places=[int(r['A-offset']),int(r['B-offset'])]
        gold={int(r[k+'-offset']) for k in ['A','B'] if r[k+'-coref']=='TRUE'}
        assert sorted(gold)==a['gold']
        assert a['positions']==(places[::-1] if view else places)
        raw=json.loads(a['raw']); assert a['stop']=='brace' and set(raw)=={'reference'}
        choice=raw['reference'];assert choice==a['choice'] and choice in ('A','B','hold','neither')
        proposal={'A':a['positions'][0],'B':a['positions'][1]}.get(choice,choice)
        assert proposal==a['proposal']
        good=(proposal=='neither' and not gold) or (isinstance(proposal,int) and gold=={proposal})
        per[d]['correct_'+str(view)]+=good
        per[d]['wrong']+=not good and choice!='hold';per[d]['hold']+=choice=='hold'
        pairs[d,i].append((proposal,good,choice))
    for (d,i),p in pairs.items():
        assert len(p)==2
        per[d]['both_correct']+=all(x[1] for x in p)
        per[d]['same_label']+=p[0][2] in ('A','B') and p[0][2]==p[1][2]
        per[d]['stable_coordinate']+=isinstance(p[0][0],int) and p[0][0]==p[1][0]
        per[d]['stable_wrong']+=isinstance(p[0][0],int) and p[0][0]==p[1][0] and not p[0][1]
    assert len(records)==96 and len(pairs)==48
    for d,c in per.items():
        for k,v in c.items():assert summary['results'][d][k]==v,(d,k,v)
    return {'verified_records':len(records),'groups_across_depths':len(pairs),'counts':dict(per)}

if __name__=='__main__':
    run=Path(sys.argv[2]);r=audit(Path(sys.argv[1]),run)
    (run/'audit.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    print(json.dumps(r))
