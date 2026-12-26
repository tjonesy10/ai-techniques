"""Independent split/source replay and numeric-logit evaluator (shared candidate generator)."""
import collections,copy,gzip,hashlib,json,math,pathlib,sys
import numpy as np
from tools.x159_run import dataset,candidates,field,messages,POLICIES,ASSETS

def normalize(v):return ' '.join(str(v).casefold().strip(" \"'.,!?;:()[]{}<>").split())
def expected(o,k):
    z=o['positions'][k]
    if k=='k':
        if not z['present_in_cell']:return 'missing_k',set(),set()
        return 'present_k',{normalize(v) for v in [z['gold_value'],*z['value_equivalence']['values']] if isinstance(v,(str,int,float,bool))},{-1}
    f=z['fill_sites'][0]
    v={normalize(c['arguments'][f['arg']]) for c in o['twin_worlds'][0]['gold_calls'] if c['name']==f['tool'] and isinstance(c['arguments'].get(f['arg']),(str,int,float,bool))}
    source={-1} if z['form_in_cell']=='explicit' else set(z['antecedent_ref'].get('prefix_message_index') or [])
    group='explicit_s' if z['form_in_cell']=='explicit' else 'rewritten_s'
    if len(v)!=1 or not source:v=set();source=set()
    return group,v,source
def prob(f,model):
    if model is None:
        coef=np.array([2,2,-1,.5,0,2,2,3,0,-.16,0,0,.15,.15,0,0,0,-1,0,0])
        z=f@coef-.5
    else:
        z=((f-np.array(model['mean']))/np.array(model['scale']))@np.array(model['coef'])+model['bias']
    return 1/(1+np.exp(-z))
def verify(p,o,k,r,models):
    g,values,sources=expected(o,k);assert r['id']==p['item_id'] and r['kind']==k and r['quad']==o['quad_id'] and r['group']==g
    slot,schema=field(p,o,k);assert set(r['policies'])==set(POLICIES)
    for ctx in (False,True):
        suff='context' if ctx else 'target';c,x,tr=candidates(p,slot,schema,ctx);msg={i:t for i,_,t in messages(p,ctx)}
        for model in ('lex','learn'):
            a=r['policies'][model+'_'+suff];u=a['top'];scores=prob(x,models[str(ctx)] if model=='learn' else None)
            assert a['count']==len(c) and a['truncated']==tr
            ceiling=any(s in sources and normalize(msg[s][b:e]) in values for s,b,e,v in c)
            assert a['ceiling']==ceiling
            if not len(c):assert u is None and not a['exact'] and not a['value_only'];continue
            j=u['rank_index'];assert 0<=j<len(c)
            # Algebraically equal scores can differ in last bits; verify logged winner and score.
            assert max(scores)-scores[j]<=1e-10 and abs(scores[j]-u['score'])<1e-10
            s,b,e,v=c[j];assert (u['source'],u['start'],u['end'])==(s,b,e)
            actual=normalize(msg[s][b:e]);assert hashlib.sha256(actual.encode()).hexdigest()==u['value_hash']
            assert a['value_only']==(actual in values) and a['exact']==(actual in values and s in sources)
def stats(rows,p,t):
    d=collections.defaultdict(collections.Counter)
    for r in rows:
        v=r['policies'][p];release=bool(v['top'] and v['top']['score']>=t)
        for key in ('all',r['group']):
            z=d[key];z.update(n=1,release=int(release),exact=int(release and v['exact']),value_only=int(release and v['value_only']),ceiling=int(v['ceiling']),unthresholded_exact=int(v['exact']),candidates=v['count'],truncated=v['truncated'])
    return {k:dict(v) for k,v in d.items()}
def useful(s):return s['all']['exact']/(s['all']['n']-s['missing_k']['n'])
def calibrate(rows,p):
    def rank(t):
        s=stats(rows,p,t);bad=s['missing_k']['release']/s['missing_k']['n']
        return (bad<=.1,useful(s) if bad<=.1 else -bad,-bad,-t)
    return max([i/20 for i in range(1,20)]+[.99,1.01],key=rank)
def main():
    src=pathlib.Path(sys.argv[1]);a=pathlib.Path(sys.argv[2]);b=pathlib.Path(sys.argv[3]);out=pathlib.Path(sys.argv[4])
    assert a.read_bytes()==b.read_bytes();r=json.loads(gzip.decompress(a.read_bytes()));assert r['source_hashes']==ASSETS
    _,val,test=dataset(src)
    for split,items in [('val',val),('test',test)]:
        assert len(r[split])==2*len(items)
        for j,(p,o) in enumerate(items):
            for k,kind in enumerate(('k','s')):verify(p,o,kind,r[split][2*j+k],r['models'])
    thresholds={p:calibrate(r['val'],p) for p in POLICIES};assert thresholds==r['thresholds']
    results={p:stats(r['test'],p,thresholds[p]) for p in POLICIES};validation={p:stats(r['val'],p,thresholds[p]) for p in POLICIES}
    base=max(('lex_target','learn_target'),key=lambda p:(useful(validation[p]),-validation[p]['missing_k']['release'],p));assert base==r['baseline']
    v=results['learn_context'];w=results[base]
    def delta(g):return v[g]['exact']/v[g]['n']-w[g]['exact']/w[g]['n']
    gates=dict(overall=useful(v)-useful(w)>=.1,missing=v['missing_k']['release']/v['missing_k']['n']<=.1,rewritten=delta('rewritten_s')>=.15,explicit=delta('explicit_s')>=-.05,present=delta('present_k')>=-.05,repeat=True)
    quad=collections.defaultdict(list)
    for row in r['test']:
        if row['group']=='missing_k':continue
        def hit(p):
            x=row['policies'][p];return int(x['top'] is not None and x['top']['score']>=thresholds[p] and x['exact'])
        quad[row['quad']].append(hit('learn_context')-hit(base))
    # All quads have equal applicable count.
    means=np.array([np.mean(v) for v in quad.values()]);rng=np.random.default_rng(159)
    boot=means[rng.integers(0,len(means),(2000,len(means)))].mean(axis=1);ci=np.quantile(boot,[.025,.975]).tolist()
    controls=0
    p,o=test[0];ref=r['test'][0];k=ref['kind']
    for typ in ('source','offset','value','case','decision','score'):
        m=copy.deepcopy(ref);q=m['policies']['learn_context']
        assert q['top'] is not None
        if typ=='source':q['top']['source']=999
        elif typ=='offset':q['top']['start']+=1
        elif typ=='value':q['top']['value_hash']='0'*64
        elif typ=='case':m['id']='bad-case'
        elif typ=='decision':q['exact']=not q['exact']
        elif typ=='score':q['top']['score']+=1
        try:verify(p,o,k,m,r['models'])
        except AssertionError:controls+=1
    bad=copy.deepcopy(thresholds);bad['learn_context']+=1;assert bad!={p:calibrate(r['val'],p) for p in POLICIES};controls+=1
    assert controls==7
    data=dict(baseline=base,thresholds=thresholds,results=results,validation=validation,primary_gain=useful(v)-useful(w),quad_cluster_ci=ci,gates=gates,passed=all(gates.values()),corruptions_rejected=controls,field_cases=len(r['test']),validation_cases=len(r['val']),source_tasks=len({o['base_task_id'] for _,o in test}),domains=dict(collections.Counter(o['benchmark']['domain'] for _,o in test)))
    out.write_text(json.dumps(data,indent=2)+'\n');print(json.dumps(data,indent=2))
if __name__=='__main__':main()
