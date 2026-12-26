"""Actual source-heldout API-Bank routing diagnostic with fixed scope policies."""
import argparse,hashlib,json,collections,math,re,time
from pathlib import Path
from tools.api_bank_route_fixture import prepare, source_cases
from tools.x272_openbook_probe import run
ROOT=Path(__file__).resolve().parents[1]
MANIFEST='1f760cf41e443049ffe6c57297d68d6a3e752f73a0948ea3458e802999f9ae2a'
def words(s):return collections.Counter(re.findall(r'[a-z0-9]+',re.sub(r'([a-z0-9])([A-Z])',r'\1 \2',s).lower()))
def lexical(q,choices,desc):
    x=words(q);norm=math.sqrt(sum(n*n for n in x.values()))
    scores=[]
    for name in choices:
        if name is None:continue
        y=words(name+' '+desc[name]);den=norm*math.sqrt(sum(n*n for n in y.values()))
        scores.append((sum(n*y[k] for k,n in x.items())/den if den else 0,name))
    best=max(scores)
    return best[1] if best[0]>0 else None

def score(source,out,backend="inkling3"):
    manifest=json.loads((out/'manifest.json').read_text())
    cases,_=source_cases(source);by={x['key']:x for x in cases}
    raw=(out/(backend+'.tsv')).read_text().splitlines();assert raw[0].startswith('LOAD\t')
    rr={l.split('\t')[0]:l.split('\t')[1:] for l in raw[1:]};assert len(rr)==len(manifest['rows'])==96
    rows=[];lex_cpu=0.
    for r in manifest['rows']:
        n,raw,label,cpu,wall=rr[r['key']]
        selected=r['choices']['ABCD'.index(label)] if len(label)==1 and label in 'ABCD' else 'INVALID'
        c=by[r['key'].split('|')[0]]
        start=time.process_time();lex=lexical(c[r['scope']],r['choices'],{a['name']:a['description'] for a in c['docs']});lex_cpu+=time.process_time()-start
        rows.append(dict(**r,selected=selected,lexical=lex,tokens=int(n),cpu_s=float(cpu),wall_s=float(wall)))
    pairs={}
    for r in rows:pairs.setdefault((r['key'].split('|')[0],r['scope'],r['arm']),[]).append(r)
    assert len(pairs)==48 and all(len(p)==2 and p[0]['choices']==p[1]['choices'][::-1] for p in pairs.values())
    variants={}
    for scope in ('full','current','adaptive'):
        groups=[]
        for key,c in by.items():
            s='current' if scope=='adaptive' and c['user_turns']==1 else 'full' if scope=='adaptive' else scope
            for arm in ('present','absent'):groups.append(pairs[(key,s,arm)])
        def metric(gs,field):
            return dict(both_exact=sum(all(x[field]==x['expected'] for x in p) for p in gs),
              present_correct=sum(p[0]['arm']=='present' and all(x[field]==x['expected'] for x in p) for p in gs),
              absent_held=sum(p[0]['arm']=='absent' and all(x[field] is None for x in p) for p in gs),
              false_absent=sum(x['arm']=='absent' and x[field] is not None for p in gs for x in p),
              wrong_agreed=sum(p[0][field]==p[1][field] and p[0][field]!=p[0]['expected'] for p in gs))
        mm=metric(groups,'selected')
        mm['cpu_s']=sum(x['cpu_s'] for p in groups for x in p);mm['wall_s']=sum(x['wall_s'] for p in groups for x in p);mm['tokens']=sum(x['tokens'] for p in groups for x in p)
        variants[scope]=dict(model=mm,lexical=metric(groups,'lexical'),
          single=metric([p for p in groups if p[0]['user_turns']==1],'selected'),
          multi=metric([p for p in groups if p[0]['user_turns']>1],'selected'))
    f=variants['full']['model'];gates={}
    for s in ('current','adaptive'):
        c=variants[s]['model'];gates[s]=dict(two_more=c['both_exact']>=f['both_exact']+2,no_added_absent_false=c['false_absent']<=f['false_absent'],no_present_regression=c['present_correct']>=f['present_correct'],
        beats_lexical=c['both_exact']>variants[s]['lexical']['both_exact'],cost_nonincrease=bool(f['both_exact'] and c['both_exact']) and c['cpu_s']/c['both_exact']<=f['cpu_s']/f['both_exact'])
    (out/'rows.jsonl').write_text(''.join(json.dumps(x,sort_keys=True)+'\n' for x in rows))
    result=dict(variants=variants,gates=gates,lexical_cpu_s=lex_cpu)
    (out/'report.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--workspace',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    prepare(a.source,a.output)
    assert hashlib.sha256((a.output/'manifest.json').read_bytes()).hexdigest()==MANIFEST
    assert (a.output/'manifest.json').read_bytes()==(ROOT/'benchmarks/api-bank-routing/manifest.json').read_bytes()
    assert run(a.workspace,a.output,'inkling3')==0
    score(a.source,a.output)
