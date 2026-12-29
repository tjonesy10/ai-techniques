"""Recount raw model bytes against a separately stored typed reference."""
import json,sys,time,re,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text())
def clauses(s):return [v.strip().removesuffix('.') for v in s.split('. ') if v.strip()]
def literal_index():
    old={r['id']:r['history'] for r in load('fixtures/x489/histories.json')}
    index={}
    for spec in load('fixtures/x489/sources.json'):
        f=spec['family']; opt=spec['options']
        new=clauses(old[f+'/direct'][0]); prev=clauses(old[f+'/override'][0])
        assert len(new)==len(prev)==len(opt),(f,new,prev,opt)
        index[f]={s:(a,b) for s,a,b in zip(opt,prev,new)}
    return index
def lexical(case,idx):
    start=dict.fromkeys(case['options'],'hold')
    for turn in case['turns']:
        for key,(a,b) in idx.items():
            old,new=a.lower() in turn.lower(),b.lower() in turn.lower()
            if old or new:start[key]='hold' if old and new else case['options'][key][new]
    return start
def decode(row,raw):
    try:
        v=json.loads(raw)
        assert type(v)==dict and set(v)=={'choices'} and type(v['choices'])==list
        assert len(v['choices'])==len(row['order'])
        assert all(x in ('A','B','H') for x in v['choices'])
        return {s:('hold' if a=='H' else row['mapping'][s]['AB'.index(a)]) for s,a in zip(row['order'],v['choices'])}
    except (ValueError,TypeError,AssertionError,KeyError):return None
def score(path):
    prompts=load('fixtures/x490/prompts.json'); cases={r['id']:r for r in load('fixtures/x490/cases.json')}; gold=load('fixtures/x490/reference.json')
    rows={r['id']:r for r in prompts}; raw={}; loadstats=None
    for line in Path(path).read_text().splitlines():
        f=line.split('\t')
        if f[0]=='LOAD':
            assert loadstats is None;loadstats=list(map(float,f[1:]));continue
        assert len(f)==7 and f[0] in rows and f[0] not in raw,line
        raw[f[0]]=dict(text=bytes.fromhex(f[2]).decode('utf-8',errors='replace'),prompt_tokens=int(f[1]),generated_tokens=int(f[3]),stop=f[4],cpu_s=float(f[5]),wall_s=float(f[6]))
    index=literal_index(); start=time.process_time()
    base={c:lexical(r,index[c.split('/')[0]]) for c,r in cases.items()}
    base_cpu=time.process_time()-start
    def counts(entries):
        out=collections.Counter()
        for c,p in entries:
            g=gold[c];out['cases']+=1;out['exact']+=p==g;out['missing_generations']+=p is None
            for s,truth in g.items():
                pred=(p or {}).get(s,'missing')
                out['slots']+=1
                out['correct_slots']+=pred==truth
                out['wrong_slots']+=pred not in ('hold','missing') and pred!=truth
                out['held_known_slots']+=pred=='hold' and truth!='hold'
                out['false_filled_unknown']+=truth=='hold' and pred not in ('hold','missing')
            out['full_wrong_contracts']+=p is not None and all(v!='hold' for v in p.values()) and p!=g
        return dict(out)
    pred={i:decode(r,raw[i]['text']) if i in raw and raw[i]['stop']=='brace' else None for i,r in rows.items()}
    groups={a:counts([(r['case'],pred[i]) for i,r in rows.items() if r['arm']==a]) for a in ['full','latest','flip']}
    groups['literal']=counts(base.items())
    by_kind={k:counts([(r['case'],pred[i]) for i,r in rows.items() if r['arm']=='full' and r['case'].split('/')[1]==k]) for k in sorted({c.split('/')[1] for c in cases})}
    pairs=[r['case'] for r in prompts if r['arm']=='latest']
    paired={a:counts([(c,pred[c+'@'+a]) for c in pairs]) for a in ['full','latest']}
    flips=[r['case'] for r in prompts if r['arm']=='flip']
    flip_agreement=sum(pred[c+'@full'] is not None and pred[c+'@full']==pred[c+'@flip'] for c in flips)
    fams={c.split('/')[0] for c in cases}
    direct_good=[f for f in sorted(fams) if pred[f+'/direct@full']==gold[f+'/direct'] and pred[f+'/direct@flip']==gold[f+'/direct']]
    path_fail=[f for f in direct_good if any(pred[f+'/'+k+'@full']!=gold[f+'/'+k] for k in ['split','cancel','partial_override'])]
    # Mutated response checks: bad lengths, illegal labels, extra keys and invalid types.
    reject=0
    for r in prompts:
        n=len(r['order'])
        for v in [{'choices':['A']*(n-1)},{'choices':['C']*n},{'choices':['H']*n,'extra':1},{'choices':'A'*n}]:
            assert decode(r,json.dumps(v)) is None;reject+=1
    result=dict(groups=groups,by_kind=by_kind,paired=paired,flip_agreement=flip_agreement,flip_total=len(flips),direct_good=direct_good,path_fail=path_fail,decoder_controls=reject,actual_generations=len(raw),load=loadstats,literal_cpu_s=base_cpu,generated_cpu_s=sum(x['cpu_s'] for x in raw.values()),predictions=pred,baseline=base,raw=raw)
    return result
if __name__=='__main__':print(json.dumps(score(sys.argv[1]),indent=2,sort_keys=True))
