"""Independent temporal simulator, set grammar, likelihood and decision audit."""
import argparse,collections,copy,gzip,hashlib,itertools,json,math,pathlib,random,resource,time
import numpy as np
SEEDS=range(18600,18632);POLICIES=('stale','cumulative','window','hazard-passive','hazard-info','hazard-risk','check-all')
E=.125;F=.01;H=1/32;C=.2
def sha(v):return hashlib.sha256(v).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def mask(s):return sum(2**i for i in s)
def grammar():
    U=set(range(32));bits=[{x for x in U if x//(2**i)%2} for i in range(5)]
    narrow={frozenset(U.intersection(*(bits[i] for i in ix))) for n in range(6) for ix in itertools.combinations(range(5),n)}
    rules=narrow|{a|b for a,b in itertools.combinations_with_replacement(narrow,2)}|{frozenset(a^b) for a,b in itertools.combinations(bits,2)}
    ss=sorted(rules,key=mask);return ss,np.array([[int(s in r) for r in ss] for s in range(32)],dtype=np.float64)
def world(seed):
    rng=random.Random(seed);a,b=rng.sample(list(range(5)),2);c,d=rng.sample([x for x in range(5) if x not in (a,b)],2)
    bits=[{s for s in range(32) if s//2**i%2} for i in range(5)]
    initial=bits[a]&bits[b];xor=bits[a]^bits[b];either=bits[a]|bits[b];alt=bits[c]&bits[d];last=bits[a]|bits[c];major={s for s in range(32) if sum(s in bit for bit in bits)>=3}
    regime=seed%4;noise=1+(seed//4)%2;transitions=[(0,initial)]
    if regime==1:transitions.append((32+rng.randint(-4,4),either))
    elif regime==2:transitions.extend([(24+rng.randint(-4,4),xor),(48+rng.randint(-4,4),alt),(72+rng.randint(-4,4),last)])
    elif regime==3:transitions.extend([(32+rng.randint(-4,4),major),(64+rng.randint(-4,4),initial)])
    rng=random.Random(seed+10000);tasks=[]
    for j in range(3):
        v=list(range(32));rng.shuffle(v);tasks+=v
    rng=random.Random(seed+20000);p=list(range(32));rng.shuffle(p);initialobs=[[s,int(s in initial),1] for s in p[:16]]
    rng=random.Random(seed+40000);noise_table=np.array([[int(rng.randrange(8)<noise) for s in range(32)] for t in range(96)],dtype=np.uint8)
    truth=[next(rule for at,rule in reversed(transitions) if at<=t) for t in range(96)]
    return dict(seed=seed,regime=regime,noise_numerator=noise,phases=[[a,mask(s)] for a,s in transitions],tasks=tasks,initial=initialobs,flips_sha256=sha(noise_table.tobytes())),truth,noise_table
def likelihood(T,e):
    s,y,exact=e;error=F if exact else E
    return np.where(T[s]==y,1-error,error)
def normalized(z):
    w=np.exp(z-z.max());return w/w.sum()
def all_score(T,obs):
    z=np.zeros(T.shape[1]); 
    for e in obs:z+=np.log(likelihood(T,e))
    return z
def select(T,w,x,kind):
    if kind in ('cumulative','window','hazard-passive'):return x
    p=T@w;dist=[round(abs(float(v)-.5),12) for v in p]
    if kind=='hazard-info':return min(range(32),key=lambda q:(dist[q],q))
    # Alternative calculation: compute outcome-conditioned posterior
    # predictive distribution explicitly for every possible query.
    likelihood1=E+(1-2*E)*T;weighted=likelihood1*w[None,:];py=weighted.sum(axis=1);one=weighted@T.T;zero=p[None,:]-one
    r1=np.minimum(one/py[:,None],C)*py[:,None];r0=np.minimum(zero/(1-py[:,None]),C)*(1-py[:,None]);joint_risk=r1+r0
    score=.5*joint_risk[:,x]+.5*joint_risk.mean(axis=1)
    return min(range(32),key=lambda q:(round(float(score[q]),12),dist[q],q))
def close(a,b):
    if a is None or b is None:return a is b
    return abs(a-b)<1e-10
def observe(T,policy,e,events,z,w):
    if policy=='window':
        events=(events+[list(e)])[-16:];w=normalized(all_score(T,events))
    elif policy=='cumulative':
        z=z+np.log(likelihood(T,e));w=normalized(z)
    elif policy.startswith('hazard'):
        w=w*likelihood(T,e);w=w/w.sum()
    return events,z,w
def check_checkpoint(ck,seed,tick,policy,events,z,w,stale):
    assert (ck['seed'],ck['tick'],ck['policy'])==(seed,tick,policy)
    raw=ck['state'];saved=json.loads(raw);assert canon(saved)==raw and ck['bytes']==len(raw.encode()) and ck['sha256']==sha(raw.encode()) and saved['kind']==policy
    if policy=='window':assert saved['e']==events
    elif policy=='cumulative':assert np.allclose(saved['z'],z,atol=1e-10,rtol=0)
    elif policy.startswith('hazard'):assert np.allclose(saved['w'],w,atol=1e-10,rtol=0)
    elif policy=='stale':assert saved['stale']==stale
    else:assert saved=={'kind':'check-all'}
def add(s,row,prob):
    s['n']+=1;s['correct']+=int(row['final']==row['true']);s['invalid']+=int(row['final'] and not row['true']);s['missed']+=int(not row['final'] and row['true']);s['checks']+=row['checked'];s['diagnostics']+=int(row['query'] is not None);s['valid']+=row['true'];s['releases']+=row['final']
    if prob is not None:
        s['brier_sum']+=(prob-row['true'])**2;s['brier_n']+=1
def empty():return dict(n=0,correct=0,invalid=0,missed=0,checks=0,diagnostics=0,valid=0,releases=0,brier_sum=0.,brier_n=0)
def verify(data,mut=None,stop_first=False):
    rules,T=grammar();assert data['hypotheses']==len(rules) and data['grammar_sha256']==sha(np.array([mask(s) for s in rules],dtype=np.uint32).tobytes()) and data['matrix_bytes']==T.nbytes and data['belief_vector_bytes']==T.shape[1]*8
    assert len(data['worlds'])==32 and len(data['rows'])==32*96*7 and len(data['checkpoints'])==32*7*2
    groups=collections.defaultdict(empty);ridx=0;cidx=0;max_checkpoint=collections.defaultdict(int)
    for i,seed in enumerate(SEEDS):
        wd,truth,noise=world(seed);assert wd==data['worlds'][i]
        for policy in POLICIES:
            events=[list(e) for e in wd['initial']];z=all_score(T,events);w=normalized(z);stale=int(np.argmax(w))
            for tick,state in enumerate(wd['tasks']):
                row=data['rows'][ridx];ridx+=1;actual=int(state in truth[tick]);probe=obs=prob=before=None
                if policy=='check-all':check=1
                elif policy=='stale':before=prob=float(T[state,stale]);check=int(round(prob,12)>=C)
                else:
                    if policy.startswith('hazard'):w=(1-H)*w+H/len(w);w/=w.sum()
                    before=float(T[state]@w);probe=select(T,w,state,policy);obs=int(probe in truth[tick])^int(noise[tick,probe]);events,z,w=observe(T,policy,[probe,obs,0],events,z,w);prob=float(T[state]@w);check=int(round(prob,12)>=C)
                final=actual if check else 0
                if check:events,z,w=observe(T,policy,[state,actual,1],events,z,w)
                assert (row['seed'],row['tick'],row['policy'],row['state'],row['query'],row['diagnostic'],row['checked'],row['authority_label'],row['final'],row['true'])==(seed,tick,policy,state,probe,obs,check,actual if check else None,final,actual)
                assert close(row['before'],before) and close(row['prob'],prob)
                post=any(0<=tick-at<8 for at,_ in wd['phases'][1:])
                for k in (policy,f'{policy}/regime{wd["regime"]}/noise{wd["noise_numerator"]}',f'{policy}/'+('postchange8' if post else 'other')):add(groups[k],row,prob)
                if tick in (31,63):
                    ck=data['checkpoints'][cidx];cidx+=1;check_checkpoint(ck,seed,tick,policy,events,z,w,stale);max_checkpoint[policy]=max(max_checkpoint[policy],ck['bytes'])
                if stop_first and ridx>100:raise RuntimeError('control was not rejected in early rows')
    assert ridx==len(data['rows']) and cidx==len(data['checkpoints'])
    for k,v in groups.items():
        v['accuracy']=v['correct']/v['n'];v['check_fraction']=v['checks']/v['n'];v['brier']=v['brier_sum']/v['brier_n'] if v['brier_n'] else None
        if v['diagnostics']:
            v['break_even_cost_only_probe_per_check']=(v['n']-v['checks'])/v['diagnostics']
            v['break_even_correct_yield_probe_per_check']=(v['correct']-v['checks'])/v['diagnostics']
        else:v['break_even_cost_only_probe_per_check']=None;v['break_even_correct_yield_probe_per_check']=None
    a=groups['hazard-risk'];b=groups['hazard-passive'];gates=dict(accuracy=a['accuracy']>=.95,zero_invalid=a['invalid']==0,check_budget=a['check_fraction']<=.65,improvement=a['accuracy']>=b['accuracy']+.02 and a['checks']<=b['checks'])
    return dict(groups=dict(groups),gates=gates,gate_pass=all(gates.values()),rows=ridx,checkpoints=cidx,max_checkpoint_bytes=dict(max_checkpoint),hypotheses=len(rules),matrix_bytes=T.nbytes,belief_bytes=T.shape[1]*8)
def controls(data):
    n=0
    # Lightweight changes to only the challenged entry, restore after each test.
    for section,index,key,value in [('worlds',0,'noise_numerator',99),('rows',0,'true',-1),('rows',96,'query',99),('rows',96,'prob',-1),('rows',96,'authority_label',-1),('checkpoints',0,'sha256','x')]:
        target=data[section][index];old=target[key];target[key]=value
        try:verify(data,stop_first=True)
        except AssertionError:n+=1
        else:raise AssertionError('control accepted')
        finally:target[key]=old
    assert n==6;return n
def main():
    p=argparse.ArgumentParser();p.add_argument('receipt',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();st=time.perf_counter();data=json.loads(gzip.decompress(a.receipt.read_bytes()));result=verify(data);result['corruptions_rejected']=controls(data);result['receipt_sha256']=sha(a.receipt.read_bytes());result['audit_s']=time.perf_counter()-st;result['peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;assert result['audit_s']<120 and result['peak_rss_kib']<1024**2;a.out.write_text(json.dumps(result,indent=2)+'\n');print(result['gates'])
if __name__=='__main__':main()
