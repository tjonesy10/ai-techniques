"""Independent proposal readout; no execution of raw model output."""
import json,sys,collections,re,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text())
def decode(row,text):
    try:
        d=json.loads(text)
        if type(d)!=dict or set(d)!={'rule'} or type(d['rule'])!=str or d['rule'] not in row['mapping']:return None
        return row['mapping'][d['rule']]
    except (ValueError,TypeError):return None
def literal(req):
    # Strict keyword rules, no need to infer missing criteria. Deliberately favors authored examples.
    patterns={'prefix_ab':'initial two','contains_ab':'anywhere qualifies','suffix_ab':'final two','equals_ab':'string ab itself','contains_a':'one or more occurrences','all_a':'composed entirely','exact_two_a':'precisely two','at_least_two_a':'at least two'}
    hits=[k for k,p in patterns.items() if p in req.lower()]
    return hits[0] if len(hits)==1 else 'hold'
def score(path,bpath):
    prompts={r['id']:r for r in load('fixtures/x491/prompts.json')};gold=load('fixtures/x491/reference.json')
    bank=json.loads(Path(bpath).read_text());cases={r['id']:r for r in load('fixtures/x491/cases.json')};raw={};load_stats=None
    for l in Path(path).read_text().splitlines():
        f=l.split('\t')
        if f[0]=='LOAD':assert load_stats is None;load_stats=list(map(float,f[1:]));continue
        assert len(f)==7 and f[0] in prompts and f[0] not in raw
        raw[f[0]]={'text':bytes.fromhex(f[2]).decode('utf-8',errors='replace'),'tokens':int(f[1]),'gen':int(f[3]),'stop':f[4],'cpu_s':float(f[5]),'wall_s':float(f[6])}
    pred={i:decode(r,raw[i]['text']) if i in raw and raw[i]['stop']=='brace' else None for i,r in prompts.items()}
    # Admission is a bounded independent authoritative behavioral comparison, not a learned judge.
    def admitted(g,p):
        if g=='hold' or p not in bank['oracles']:return False
        return all(bank['bank'][p+'/'+d]['truth']==bank['oracles'][g] and bank['bank'][p+'/'+d]['traces_exact']==364 for d in ('float32','float16'))
    def counts(rows):
        o=collections.Counter()
        for ident,p in rows:
            g=gold[ident];o['cases']+=1;o['exact']+=g==p;o['supported']+=g!='hold';o['correct_known']+=p==g and g!='hold';o['false_fill']+=g=='hold' and p not in ('hold',None);o['wrong_known']+=g!='hold' and p not in (g,'hold',None);o['held_known']+=g!='hold' and p=='hold';o['missing']+=p is None
            ok=admitted(g,p);o['accepted']+=ok;o['wrong_accepted']+=ok and p!=g
        return dict(o)
    groups={a:counts([(r['case'],pred[i]) for i,r in prompts.items() if r['arm']==a]) for a in ('named','opaque','named_flip')}
    st=time.process_time();base={i:literal(c['requirement']) for i,c in cases.items()};base_cpu=time.process_time()-st
    groups['literal']=counts(base.items())
    flips=[r['case'] for r in prompts.values() if r['arm']=='named_flip']
    agrees=sum(pred[c+'@named'] is not None and pred[c+'@named']==pred[c+'@named_flip'] for c in flips)
    # Every eligible opposite candidate must be rejected with exact bank; all unsupported held.
    opposite_rejected=0
    for i,c in cases.items():
        for p in c['options']:
            if p!=gold[i]:assert not admitted(gold[i],p);opposite_rejected+=1
    rejects=0
    for row in prompts.values():
        for data in ({'rule':'invalid'},{'rule':None},{'rule':list(row['mapping'])[0],'extra':1},{'rules':[]}):
            assert decode(row,json.dumps(data)) is None;rejects+=1
    return dict(groups=groups,flip_agreement=agrees,flip_total=len(flips),controls=rejects,opposite_rejected=opposite_rejected,actual=len(raw),load=load_stats,raw=raw,predictions=pred,literal=base,literal_cpu_s=base_cpu)
if __name__=='__main__':print(json.dumps(score(sys.argv[1],sys.argv[2]),indent=2))
