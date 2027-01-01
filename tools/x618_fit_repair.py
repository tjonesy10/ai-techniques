"""Bounded source-isolated fit-only policies and matched residual discovery."""
from collections import Counter, defaultdict
import hashlib
import json
import random
import time
from pathlib import Path
import x617_prefix_admission as source

NAMES = ('global','last','suffix','typed','tree')
BUDGET = 2048
OUT = source.ROOT/'runs/X618-dev-001/receipt.json'

class Collector(source.PrefixCensus):
    def __init__(self, selected):
        super().__init__(selected)
        self.rows = {n: [] for n in ('base','proposal','calibration','repair')}
        self.docs = {n:set() for n in self.rows}
    def end(self, name):
        if source.tag(name)=='trace':
            doc, cohort = self.membership()
            if cohort is not None:
                bucket = int.from_bytes(doc[:8],'big') % 100
                stage = 'repair' if cohort=='repair' else ('base' if bucket<70 else 'proposal' if bucket<90 else 'calibration')
                self.docs[stage].add(doc)
                seq = tuple(self.sequence)
                traceid = source.fingerprint(self.trace['fields']['concept:name'][1])
                seen = set()
                for i in range(1,len(seq)):
                    last = seq[i-1]
                    keys = ((), (last,), seq[max(0,i-2):i], seq[max(0,i-3):i],
                            (last,seq[0],min(i,5),last in seen),
                            (last,min(i,5),last in seen),
                            seq[i-4:i] if i >= 4 else None)
                    self.rows[stage].append((doc,traceid,i,keys,seq[i]))
                    seen.add(last)
        super().end(name)

def mode(c):
    return min(c,key=lambda y:(-c[y],y))

def lookup(tab, key, fallback, threshold=5):
    c=tab.get(key)
    return mode(c) if c and sum(c.values())>=threshold else fallback

def train(rows):
    tables=[defaultdict(Counter) for _ in range(6)]
    for _,_,_,keys,y in rows:
        for j,key in enumerate(keys[:6]): tables[j][key][y]+=1
    return tables

def predictions(t, keys):
    g=mode(t[0][()])
    l=lookup(t[1],keys[1],g)
    s=lookup(t[3],keys[3],lookup(t[2],keys[2],l))
    return (g,l,s,lookup(t[4],keys[4],s),lookup(t[5],keys[5],l))

def compile_base(t):
    # Avoid repeated Counter scans in measured inference. Same lookup policy.
    return [{k:mode(c) for k,c in tab.items() if j==0 or sum(c.values())>=5} for j,tab in enumerate(t)]

def basepred(t,k,arm):
    g=t[0][()]
    if arm==0:return g
    l=t[1].get(k[1],g)
    if arm==1:return l
    if arm==4:return t[5].get(k[5],l)
    s=t[3].get(k[3],t[2].get(k[2],l))
    return s if arm==2 else t[4].get(k[4],s)

def sample_rank(row):
    return hashlib.sha256(row[0]+row[1]+row[2].to_bytes(4,'big')).digest()

def sample(rows,t,arm,errors,budget=BUDGET):
    scored=[r for r in rows if not errors or basepred(t,r[3],arm)!=r[4]]
    return sorted(scored,key=sample_rank)[:budget]

def rulekeys(k):
    return [(0,k[6])] * (k[6] is not None) + [(1,k[4])]

def learn(samples, calibration, t, arm):
    candidates=set()
    for r in samples:
        if basepred(t,r[3],arm)!=r[4]:
            candidates.update((typ,key,r[4]) for typ,key in rulekeys(r[3]))
    # Python tuple ordering is stable for same key type. Digest-based tie order.
    cands=sorted(candidates)[:4096]
    stats=defaultdict(lambda:[0,Counter(),0])
    needed={(typ,key) for typ,key,y in cands}
    for r in calibration:
        b=basepred(t,r[3],arm)
        for item in rulekeys(r[3]):
            if item in needed:
                z=stats[item];z[0]+=1;z[1][r[4]]+=1;z[2]+=b==r[4]
    passed=[]
    for typ,key,y in cands:
        n,c,old=stats[(typ,key)]
        good=c[y]
        if n>=10 and good*5>=4*n and good-old>=3:
            passed.append((good-old,n,typ,key,y))
    passed.sort(key=lambda x:(-x[0],-x[1],x[2],x[3],x[4]))
    rules=tuple((typ,key,y) for _,_,typ,key,y in passed[:64])
    return rules,len(candidates),len(cands),len(passed)

def compile_rules(rules):
    m={}
    for rank,(typ,key,y) in enumerate(rules):m.setdefault((typ,key),(rank,y))
    return m

def apply(t,k,arm,rules):
    hits=[rules[item] for item in rulekeys(k) if item in rules]
    return min(hits)[1] if hits else basepred(t,k,arm)

def score(rows, fn):
    start=time.process_time()
    out=[fn(r[3]) for r in rows]
    cpu=time.process_time()-start
    correct=sum(p==r[4] for p,r in zip(out,rows))
    return correct,cpu,out

def interval(a,b,rows):
    bydoc=defaultdict(lambda:[0,0])
    for x,y,r in zip(a,b,rows):
        z=bydoc[r[0]];z[0]+=(x==r[4])-(y==r[4]);z[1]+=1
    vals=[bydoc[k] for k in sorted(bydoc)]
    rng=random.Random(618); delta=[]
    for _ in range(200):
        pick=rng.choices(vals,k=len(vals));delta.append(sum(x[0] for x in pick)/sum(x[1] for x in pick))
    delta.sort()
    return [delta[4],delta[195]]

def experiment(c):
    start=time.process_time()
    rows=c.rows
    counts={n:len(v) for n,v in rows.items()}
    membership={n:len(s) for n,s in c.docs.items()}
    assert sum(membership.values())==len(set().union(*c.docs.values()))
    assert sum(counts[n] for n in ('base','proposal','calibration'))==c.counted['fit']['labels']
    assert counts['repair']==c.counted['repair']['labels']
    assert all(counts.values())
    tables=train(rows['base']);t=compile_base(tables)
    for r in rows['calibration']:
        assert tuple(basepred(t,r[3],i) for i in range(5))==predictions(tables,r[3])
    cal=[sum(basepred(t,r[3],i)==r[4] for r in rows['calibration']) for i in range(5)]
    arm=max(range(5),key=lambda i:(cal[i],-i))
    reports={};rules={};picks={}
    for name,err in [('uniform',False),('targeted',True)]:
        s=time.process_time()
        selected=sample(rows['proposal'],t,arm,err)
        assert len(selected)==BUDGET
        picks[name]=selected
        rule,n,cap,passed=learn(selected,rows['calibration'],t,arm)
        rules[name]=rule
        compiled=compile_rules(rule)
        reports[name]={'proposal_rows':len(selected),'distinct_candidates':n,'capped_candidates':cap,'passed_candidates':passed,'active_rules':len(rule),'calibration_correct':sum(apply(t,r[3],arm,compiled)==r[4] for r in rows['calibration']),'cpu_s':time.process_time()-s,'rule_digest':hashlib.sha256(repr(rule).encode()).hexdigest()}
    # Freeze before reading repair labels for scoring. No mutation to policies beyond this point.
    digest=hashlib.sha256(repr((arm,[sorted(d.items()) for d in t],rules)).encode()).hexdigest()
    fitting_cpu=time.process_time()-start
    preds={};metrics={}
    for i,name in enumerate(NAMES):
        correct,cpu,out=score(rows['repair'],lambda k,i=i:basepred(t,k,i))
        preds[name]=out;metrics[name]={'correct':correct,'cpu_s':cpu}
    for name,rule in rules.items():
        comp=compile_rules(rule)
        correct,cpu,out=score(rows['repair'],lambda k:apply(t,k,arm,comp))
        preds[name]=out;metrics[name]={'correct':correct,'cpu_s':cpu}
        assert all(p==next((y for typ,key,y in rule if (typ,key) in rulekeys(r[3])),basepred(t,r[3],arm)) for p,r in zip(out,rows['repair']))
    for name,out in preds.items():
        assert len(out)==counts['repair']
        assert metrics[name]['correct']==counts['repair']-sum(x!=r[4] for x,r in zip(out,rows['repair']))
    strongest=max(NAMES,key=lambda name:metrics[name]['correct'])
    bounds={name:interval(preds['targeted'],preds[name],rows['repair']) for name in ('uniform',strongest)}
    n=counts['repair'];target=metrics['targeted'];base=metrics[NAMES[arm]]
    adoption=(all(target['correct']-metrics[name]['correct']>=.02*n and bounds[name][0]>0 for name in bounds) and target['correct']>0 and base['correct']>0 and target['cpu_s']/target['correct']<=1.25*base['cpu_s']/base['correct'])
    return {'rows':counts,'documents':membership,'base_calibration':dict(zip(NAMES,cal)),'selected_base':NAMES[arm],'discovery':reports,'policy_digest':digest,'fit_and_discovery_cpu_s':fitting_cpu,'repair_metrics':metrics,'strongest_base':strongest,'paired_intervals':bounds,'adopt':adoption,'gates':[True]*5}

def main():
    # X617 code replays against original source with Collector instead of PrefixCensus.
    prior=json.loads(source.OUT.read_text()); result=OUT.with_name('source_replay.json')
    global collector
    collector=None
    def capture(selected):
        global collector
        collector=Collector(selected);return collector
    source.PrefixCensus=capture
    source.OUT=result
    source.run()
    replay=json.loads(result.read_text())
    r={'started_at':replay['started_at'],'source_replay':replay,'gates':[False]*6}
    if replay['verdict']=='ADMIT_PREFIX_COUNTS' and replay['counts']==prior['counts']:
        r['gates'][0]=True
        payload=experiment(collector)
        r['gates'][1:]=payload.pop('gates')
        r.update(payload)
    r['completed_at']=source.now()
    r['verdict']='COMPLETE_DEVELOPMENT' if all(r['gates']) else 'HOLD'
    OUT.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':
    source.resource.setrlimit(source.resource.RLIMIT_CPU,(300,305))
    main()
