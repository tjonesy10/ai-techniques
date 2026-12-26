"""Independent stdlib semantic and sampling audit of X107 receipts, no model execution."""
import argparse,collections,copy,hashlib,itertools,json,math,random,time
from pathlib import Path
LETTERS='ABCDEFGH'
def need(x,msg):
    if not x:raise ValueError(msg)
def execute(pair,v):
    v=list(v)
    for p in pair:
        if p=='A':v.reverse()
        elif p=='B':v.sort()
        elif p=='C':v.append(v.pop(0))
        elif p=='D':v.insert(0,v.pop())
        elif p=='E':v=[0-x for x in v]
        elif p=='F':v=[x if x>=0 else -x for x in v]
        elif p=='G':v=[x+1 for x in v]
        elif p=='H':v=[x+x for x in v]
        else:raise ValueError('bad code')
    return tuple(v)
PROGRAMS=[a+b for a in LETTERS for b in LETTERS]
D=[(x,y,z) for x in range(-2,3) for y in range(-2,3) for z in range(-2,3)]
SIGNATURE={p:tuple(execute(p,v) for v in D) for p in PROGRAMS}
def pick(logits,u):
    need(len(logits)==8 and all(math.isfinite(x) for x in logits),'logits')
    w=[math.exp(x-max(logits)) for x in logits]
    total=math.fsum(w)
    return next((LETTERS[i] for i in range(8) if u<math.fsum(w[:i+1])/total),LETTERS[-1])
def maximum(logits):return LETTERS[logits.index(max(logits))]
def first(pool,good,complete=False):
    hits=[i for i,p in enumerate(pool) if p in good]
    selected=pool[hits[0]] if hits else None
    return selected,len(pool) if complete or not hits else hits[0]+1
def audit(data):
    need(len(data['rows'])==128 and data['first_contexts']==128,'coverage')
    need(data['model_params']==134515008 and len(set(data['token_ids']))==8,'model identity')
    need(0<data['elapsed_s']<=600 and data['peak_kib']<=5*1024*1024,'resource cap')
    rows=data['rows'];expected=[];counts=collections.defaultdict(collections.Counter)
    totals=collections.defaultdict(float);prob_checks=0;contexts=0;ft=tt=0;oracle_checks=0
    adaptive=[]
    for ix,r in enumerate(rows):
        pair=PROGRAMS[ix//2];reg=('narrow','rich')[ix%2]
        examples=([(0,1,2),(1,1,2)] if reg=='narrow' else [(-2,0,1),(2,-1,0)])
        public=[[list(v),list(execute(pair,v))] for v in examples]
        need(r['index']==ix and r['target']==pair and r['regime']==reg and r['public']==public,'public specification')
        visible={p for p in PROGRAMS if all(execute(p,x)==tuple(y) for x,y in public)}
        truth=SIGNATURE[pair];semantic={p for p in PROGRAMS if SIGNATURE[p]==truth};oracle_checks+=64*125
        rng=random.Random(107000+ix)
        uv=[(rng.random(),rng.random()) for _ in range(8)];f=r['first_logits']
        choices=[pick(f,u) for u,_ in uv];g=maximum(f);prob_checks+=len(f)
        need(choices==r['first_choices'] and g==r['greedy_first'],'first draws')
        need(set(r['second_logits'])==set(choices+[g])==set(r['second_tokens']),'conditional coverage')
        contexts+=len(r['second_logits']);ft+=r['first_tokens'];tt+=sum(r['second_tokens'].values())
        need(0<r['first_tokens']<=384 and all(0<x<=384 for x in r['second_tokens'].values()),'context length')
        for v in r['second_logits'].values():
            need(len(v)==8 and all(math.isfinite(x) for x in v),'second logits')
            prob_checks+=len(v)
        greedy=g+maximum(r['second_logits'][g])
        model=[c+pick(r['second_logits'][c],uv[j][1]) for j,c in enumerate(choices)]
        rng=random.Random(207000+ix);uniform=[rng.choice(LETTERS)+rng.choice(LETTERS) for i in range(8)]
        need(greedy==r['greedy'] and model==r['pool'] and uniform==r['uniform'],'sample receipt')
        need(r['pool_semantic_valid']==sum(p in semantic for p in model) and r['pool_visible_valid']==sum(p in visible for p in model) and r['pool_unique']==len(set(model)),'pool counts')
        arms={'greedy':(greedy,1,0,0)}
        def add(name,pool,complete=False):
            p,k=first(pool,visible,complete);arms[name]=(p,k,k*2,0)
        add('greedy-verified',[greedy])
        for n in (1,2,4,8):
            z=model[:n];selected=collections.Counter(z).most_common(1)[0][0]
            arms[f'majority/{n}']=(selected,n,0,0)
            add(f'model-verified/{n}',z)
            add(f'uniform-verified/{n}',uniform[:n])
        adaptive.append(arms['model-verified/8'][1])
        add('fixed-eight',model,True)
        add('exact-first',PROGRAMS)
        ec={SIGNATURE[p] for p in visible}
        arms['exact-safe']=(min(visible) if len(ec)==1 else None,64,128,125*len(visible))
        actual=r['decisions']['exact-safe']
        need(actual['visible_matches']==len(visible) and actual['equiv_classes']==len(ec),'proof class')
        expected.append((arms,visible,semantic,reg))
    random.Random(307000).shuffle(adaptive)
    decisions=0
    for r,(arms,visible,semantic,reg),cap in zip(rows,expected,adaptive,strict=True):
        need(cap==r['random_cap'],'matched allocation')
        p,k=first(r['pool'][:cap],visible,True);arms['matched-random']=(p,k,2*k,0)
        need(set(arms)==set(r['decisions']),'policy coverage')
        for name,(p,k,check,proof) in arms.items():
            actual=r['decisions'][name]
            need((p,k,check,proof)==(actual['selected'],actual['draws'],actual['example_checks'],actual['proof_evals']),'selection or operation count')
            yes=p in semantic;vis=p in visible
            need(actual['correct']==yes and actual['visible_pass']==vis,'semantic score')
            need(math.isfinite(actual['check_s']) and actual['check_s']>=0,'time')
            for re in ('all',reg):
                key=f'{re}:{name}';c=counts[key]
                c.update(n=1,correct=int(yes),wrong=int(p is not None and not yes),abstain=int(p is None),visible_pass=int(vis),
                         draws=k,example_checks=check,proof_evals=proof)
                totals[key]+=actual['check_s']
            decisions+=1
    need(set(data['metrics'])==set(counts),'metric coverage')
    for key,m in data['metrics'].items():
        c=counts[key]
        for k in c:need(c[k]==m[k],f'aggregate {key} {k}')
        need(math.isclose(totals[key],m['check_s'],rel_tol=1e-9,abs_tol=1e-12),'time totals')
    need(data['first_tokens']==ft and data['second_tokens']==tt and data['second_contexts']==contexts,'context totals')
    need(counts['all:model-verified/8']['draws']==counts['all:matched-random']['draws'],'draw equality')
    return dict(tasks=128,policy_decisions=decisions,logit_checks=prob_checks,logical_program_domain_pairs_covered=oracle_checks,unique_signature_input_evaluations=len(PROGRAMS)*len(D),
                distinct_semantic_programs=len(set(SIGNATURE.values())),conditional_contexts=contexts,
                scope='independent public specification, sampling, full-domain semantic, proof and metric audit; not an independent transformer implementation')
def main():
    p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);p.add_argument('output',type=Path);z=p.parse_args()
    st=time.perf_counter();data=json.loads(z.receipt.read_text());out=audit(data)
    controls={
        'example':lambda x:x['rows'][0]['public'][0][1].__setitem__(0,999),
        'sample':lambda x:x['rows'][0]['pool'].__setitem__(0,'ZZ'),
        'conditional':lambda x:x['rows'][0]['second_logits'].clear(),
        'selection':lambda x:x['rows'][0]['decisions']['greedy'].__setitem__('selected','ZZ'),
        'proof':lambda x:x['rows'][0]['decisions']['exact-safe'].__setitem__('equiv_classes',99),
        'missing':lambda x:x['rows'].pop(),
        'resource-count':lambda x:x['rows'][0]['decisions']['model-verified/8'].__setitem__('draws',99),
        'aggregate':lambda x:x['metrics']['all:exact-safe'].__setitem__('correct',999)}
    rejected=[]
    for name,mut in controls.items():
        alt=copy.deepcopy(data);mut(alt)
        try:audit(alt)
        except ValueError:rejected.append(name)
        else:raise ValueError('corruption accepted: '+name)
    out.update(rejected=rejected,audit_s=time.perf_counter()-st,receipt_sha256=hashlib.sha256(z.receipt.read_bytes()).hexdigest())
    z.output.write_text(json.dumps(out,indent=2)+'\n');print(out)
if __name__=='__main__':main()
