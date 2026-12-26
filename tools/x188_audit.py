"""Independent set-valued simulator, grammar and dynamic posterior replay."""
import argparse,collections,gzip,hashlib,itertools,json,pathlib,random,resource,time
import numpy as np
from .x186_audit import grammar as base_grammar,sha,canon,mask,normalized,all_score,likelihood,close
SEEDS=range(18800,18864);POLICIES=('narrow','expanded','adaptive','scheduled','check-all')
def grammar():
    base,_=base_grammar();U=set(range(32));bits=[{s for s in U if s//2**i%2} for i in range(5)];new=set()
    for n in range(6):
        for ix in itertools.combinations(range(5),n):
            for signs in itertools.product((0,1),repeat=n):
                new.add(frozenset(U.intersection(*(bits[i] if y else U-bits[i] for i,y in zip(ix,signs)))))
            for k in range(2,n):new.add(frozenset(s for s in U if sum(s in bits[i] for i in ix)>=k))
    rules=base+sorted(new-set(base),key=mask)
    return rules,np.array([[int(s in r) for r in rules] for s in range(32)],dtype=np.float64),len(base)
def world(seed):
    rng=random.Random(seed);a,b=rng.sample(list(range(5)),2);c,d=rng.sample([x for x in range(5) if x not in (a,b)],2)
    U=set(range(32));A,B,C,D=[{s for s in U if s//2**i%2} for i in (a,b,c,d)]
    old=A&B;major={s for s in U if sum(s//2**i%2 for i in range(5))>=3}
    cases=[[],[(32,A|B)],[(24,A^B),(48,C&D),(72,A|C)],[(32,major),(64,old)],[(32,A-B),(64,C-A)],[(32,U-A),(64,old)],[(32,(A&B)|(A&C)|(B&C)),(64,C-D)],[(32,A^B^C),(64,old)]]
    regime=seed%8;noise=1+(seed//8)%2;transitions=[(0,old)]+[(t+rng.randint(-4,4),s) for t,s in cases[regime]]
    rng=random.Random(seed+10000);tasks=[]
    for j in range(3):
        v=list(range(32));rng.shuffle(v);tasks+=v
    rng=random.Random(seed+20000);p=list(range(32));rng.shuffle(p);initialobs=[[s,int(s in old),1] for s in p[:16]]
    rng=random.Random(seed+40000);noise_table=np.array([[int(rng.randrange(8)<noise) for s in range(32)] for t in range(96)],dtype=np.uint8)
    truth=[next(rule for at,rule in reversed(transitions) if at<=t) for t in range(96)]
    return dict(seed=seed,regime=regime,noise_numerator=noise,phases=[[a,mask(s)] for a,s in transitions],tasks=tasks,initial=initialobs,flips_sha256=sha(noise_table.tobytes())),truth,noise_table
def empty():return dict(n=0,correct=0,invalid=0,missed=0,checks=0,probes=0,active=0,expansions=0,brier_sum=0.,brier_n=0)
def tally(v,r,prob):
    v['n']+=1;v['correct']+=int(r['final']==r['true']);v['invalid']+=int(r['final'] and not r['true']);v['missed']+=int(not r['final'] and r['true']);v['checks']+=r['checked'];v['probes']+=int(r['diagnostic'] is not None);v['active']+=r['active'];v['expansions']+=int(r['trigger'])
    if prob is not None:v['brier_sum']+=(prob-r['true'])**2;v['brier_n']+=1
def verify(data,stop=False):
    rules,T,B=grammar();N=len(rules);assert data['narrow']==B and data['expanded']==N and data['grammar_sha256']==sha(np.array([mask(s) for s in rules],dtype=np.uint32).tobytes())
    assert len(data['worlds'])==64 and len(data['rows'])==64*96*5 and len(data['checkpoints'])==64*5*2
    stats=collections.defaultdict(empty);i=j=0;maxbytes=collections.defaultdict(int);when=collections.defaultdict(list)
    def extend(w):
        ans=np.zeros(N);ans[:len(w)]=.75*w;ans[len(w):]=.25/(N-len(w));return ans
    for d,seed in enumerate(SEEDS):
        wd,truth,noise=world(seed);assert wd==data['worlds'][d]
        for policy in POLICIES:
            size=N if policy=='expanded' else B;w=normalized(all_score(T[:,:size],wd['initial']));flags=[];expanded_at=None
            for tick,state in enumerate(wd['tasks']):
                row=data['rows'][i];i+=1;actual=int(state in truth[tick]);v=p=obs=surprise=None;active=0;trigger=False
                if policy=='check-all':check=1
                else:
                    if policy=='scheduled' and tick==32:w=extend(w);size=N;trigger=True;expanded_at=tick
                    active=size;w=w*(1-1/32)+np.ones(size)/(32*size);w=w/w.sum()
                    col=T[state,:size];v=float(col@w);obs=actual^int(noise[tick,state]);w=w*likelihood(T[:,:size],[state,obs,0]);w=w/w.sum();p=float(col@w);check=int(round(p,12)>=.2)
                    if check:
                        surprise=int(round(p if actual else 1-p,12)<.15);flags=(flags+[surprise])[-8:]
                        w=w*likelihood(T[:,:size],[state,actual,1]);w=w/w.sum()
                        if policy=='adaptive' and size==B and sum(flags)>=2:w=extend(w);size=N;trigger=True;expanded_at=tick
                assert (row['seed'],row['tick'],row['policy'],row['state'],row['active'],row['diagnostic'],row['checked'],row['authority_label'],row['true'],row['final'],row['surprise'],row['trigger'])==(seed,tick,policy,state,active,obs,check,actual if check else None,actual,actual if check else 0,surprise,trigger)
                assert close(row['before'],v) and close(row['prob'],p)
                post=any(0<=tick-at<8 for at,_ in wd['phases'][1:])
                keys=[policy,f'{policy}/regime{wd["regime"]}/noise{wd["noise_numerator"]}',f'{policy}/'+('postchange8' if post else 'other')]
                if 3<=wd['regime']<=6:keys.append(policy+'/expanded-regimes')
                for k in keys:tally(stats[k],row,p)
                if trigger:when[policy].append([seed,tick])
                if tick in (31,63):
                    ck=data['checkpoints'][j];j+=1;raw=ck['state'];saved=json.loads(raw)
                    assert (ck['seed'],ck['tick'],ck['policy'])==(seed,tick,policy) and canon(saved)==raw and ck['bytes']==len(raw.encode()) and ck['sha256']==sha(raw.encode()) and saved['kind']==policy
                    if policy!='check-all':assert saved['flags']==flags and saved['expanded_at']==expanded_at and np.allclose(saved['w'],w,atol=1e-10,rtol=0)
                    else:assert saved=={'kind':'check-all'}
                    maxbytes[policy]=max(maxbytes[policy],ck['bytes'])
                if stop and i>100:raise RuntimeError('mutation should have already failed')
    assert i==len(data['rows']) and j==len(data['checkpoints'])
    for v in stats.values():
        v['accuracy']=v['correct']/v['n'];v['check_fraction']=v['checks']/v['n'];v['avg_hypotheses']=v['active']/v['n'];v['brier']=v['brier_sum']/v['brier_n'] if v['brier_n'] else None
    a=stats['adaptive'];b=stats['narrow'];c=stats['expanded']
    gates=dict(accuracy=a['accuracy']>=.95,zero_invalid=a['invalid']==0,checks=a['check_fraction']<=.65,improvement=stats['adaptive/expanded-regimes']['accuracy']>=stats['narrow/expanded-regimes']['accuracy']+.02,noninferiority=a['accuracy']>=c['accuracy']-.01,hypothesis_budget=a['active']<=.85*c['active'])
    return dict(groups=dict(stats),gates=gates,gate_pass=all(gates.values()),rows=i,checkpoints=j,narrow=B,expanded=N,matrix_bytes=T.nbytes,max_checkpoint_bytes=dict(maxbytes),expansion_events=dict(when))
def controls(data):
    n=0
    for section,index,key,value in [('worlds',0,'regime',99),('rows',0,'active',0),('rows',0,'true',-1),('rows',0,'prob',-1),('rows',0,'trigger',True),('checkpoints',0,'sha256','x')]:
        target=data[section][index];old=target[key];target[key]=value
        try:verify(data,stop=True)
        except AssertionError:n+=1
        else:raise AssertionError('control accepted')
        finally:target[key]=old
    assert n==6;return n
def main():
    p=argparse.ArgumentParser();p.add_argument('receipt',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();st=time.perf_counter();data=json.loads(gzip.decompress(a.receipt.read_bytes()));result=verify(data);result['corruptions_rejected']=controls(data);result['receipt_sha256']=sha(a.receipt.read_bytes());result['audit_s']=time.perf_counter()-st;result['peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;assert result['audit_s']<120 and result['peak_rss_kib']<1024**2;a.out.write_text(json.dumps(result,indent=2)+'\n');print(result['gates'])
if __name__=='__main__':main()
