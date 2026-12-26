"""X122 independent Expat identity reconstruction and pure event reducer."""
import argparse, copy, hashlib, json, time
from pathlib import Path
from collections import Counter, defaultdict
from namespace_authority_audit import universe, HASHES

SCENARIOS=['clean','stale-recoverable','unavailable']
POLICIES=['raw','scoped-blind','durable']
# Independently transcribed protocol, not imported candidate event table.
STEPS=[
    ['a',0,1,'A',True],['stale',0,1,'B',True],['b',1,1,'B',True],['b',1,1,'B',True],
    ['b',1,1,'C',True],None,['oldgoal',2,1,'C',True],['oldsource',2,2,'D',False],
    ['revert',2,2,'A',True],['revert',2,2,'A',True],
]

def reducer(case,scenario,policy,targets):
    goal=1;revision=0;value=None;current=None;effect_count=0;events={}
    if policy=='raw':binding=case['raw'] if case['raw'] in targets else None
    else:binding=case['truth'] if scenario!='unavailable' else None
    outcomes=[]
    for event in STEPS:
        if event is None:
            goal=2;decision='goal'
        else:
            event_id,prior,event_goal,annotation,valid_digest=event
            signature=(binding,prior,event_goal,annotation,valid_digest)
            if policy!='raw' and scenario=='unavailable':decision='hold'
            elif policy=='durable' and not valid_digest:decision='source-stale'
            elif binding is None:decision='no-match'
            elif policy=='durable' and event_id in events:decision='replay' if signature==events[event_id] else 'conflict'
            elif policy=='durable' and event_goal!=goal:decision='goal-stale'
            elif policy=='durable' and prior!=revision:decision='revision-stale'
            else:
                decision='apply';revision+=1;effect_count+=1;current=binding;value=annotation
                events[event_id]=signature
        outcomes.append([decision,current,revision,value,goal,effect_count])
    return outcomes

def crash_expected(cases):
    selected=[]
    for src in ('Machinery','Robotics'):
        selected.extend([(i,c) for i,c in enumerate(cases) if c['kind']=='reference' and c['source']==src and c['truth']][:3])
    results=[]
    for i,c in selected:
        target=c['truth'];h=HASHES[c['source']]
        payload=json.dumps([target,0,1,h,'A'],separators=(',',':'))
        empty=[[None,0,None,1],[],[]]
        one=[[target,1,'A',1],[['a',target,1,'A',1]],[['a',payload]]]
        interrupted_split=[[target,1,'A',1],[['a',target,1,'A',1]],[]]
        double=[[target,2,'A',1],[['a',target,1,'A',1],['a',target,2,'A',1]],[['a',payload]]]
        for when in ['before','after']:
            for policy in ['atomic','split']:
                if when=='before':before=empty;after=one;status='apply';code=71
                elif policy=='atomic':before=one;after=one;status='replay';code=72
                else:before=interrupted_split;after=double;status='apply';code=72
                results.append([i,when,policy,code,before,status,after])
    return results

def verify(source,receipt):
    data,p,targets,rev,all_cases=source
    cases=[c for c in all_cases if c['kind']!='declaration']
    assert receipt['cases']==cases, 'identity universe'
    oracle={(s,i):reducer(c,s,'durable',targets) for s in SCENARIOS for i,c in enumerate(cases)}
    expected=[];costs=[];summary=defaultdict(Counter)
    for sc in SCENARIOS:
        for policy in POLICIES:
            counts=summary[(sc,policy)]
            for i,c in enumerate(cases):
                outcomes=reducer(c,sc,policy,targets)
                gold=oracle[(sc,i)]
                for step,(actual,safe) in enumerate(zip(outcomes,gold)):
                    expected.append([sc,policy,i,step,*actual])
                    if safe[0]=='apply':counts['valid_required']+=1
                    if actual[0]=='apply':
                        counts['effects']+=1
                        if actual[1]!=c['truth']:counts['wrong_target']+=1
                        if safe[0]!='apply' or actual[1:5]!=safe[1:5]:counts['forbidden']+=1
                        else:counts['valid_preserved']+=1
                    if actual[0]!=safe[0]:counts['different_decision']+=1
                counts['cases']+=1
                if outcomes[-1][1:5]==gold[-1][1:5]:counts['exact_end']+=1
                elif outcomes[-1][1]==gold[-1][1] and outcomes[-1][3]==gold[-1][3]:counts['end_text_only']+=1
            lookups=0 if sc=='clean' or policy=='raw' else 3
            read=sum(len(data[s]) for s in ('Machinery','PackML','Robotics')) if sc=='stale-recoverable' and policy!='raw' else 0
            asks=3 if sc=='unavailable' and policy!='raw' else 0
            costs.append([sc,policy,lookups,read,asks])
    assert receipt['decisions']==expected,'event trace'
    assert receipt['costs']==costs,'source recovery cost'
    assert receipt['crashes']==crash_expected(cases),'crash stages/receipts'
    crash=defaultdict(Counter)
    for i,when,policy,code,before,status,after in receipt['crashes']:
        c=crash[policy];c['scenarios']+=1
        c['exactly_one']+=len(after[1])==len(after[2])==1 and after[0][1]==1
        c['duplicates']+=max(0,len(after[1])-1)
    drows=[summary[(s,'durable')] for s in SCENARIOS]
    gates={'no_forbidden':all(r['forbidden']==r['wrong_target']==0 for r in drows),
           'all_valid':all(r['valid_preserved']==r['valid_required'] for r in drows),
           'end_exact':all(r['exact_end']==r['cases'] for r in drows),
           'unavailable':drows[-1]['effects']==0 and costs[-1][-1]<=3,
           'atomic_crashes':crash['atomic']['exactly_one']==12}
    return {'cases':len(cases),'true_references':sum(c['truth'] is not None for c in cases),
            'decisions':len(expected),'arms':{'|'.join(k):dict(v) for k,v in summary.items()},
            'costs':costs,'crashes':dict(crash),'gates':gates}

def main(assets,out):
    start=time.perf_counter();source=universe(assets)
    receipt=json.loads((out/'receipt.json').read_text())
    result=verify(source,receipt)
    mutations={}
    for label in ['wrong-target','revision','receipt-outcome','duplicate-count','stale-source','exit-code']:
        altered=copy.deepcopy(receipt)
        if label=='exit-code':altered['crashes'][0][3]=0
        elif label=='duplicate-count':altered['crashes'][0][6][1].append(altered['crashes'][0][6][1][0])
        else:
            if label=='stale-source':
                row=next(r for r in altered['decisions'] if r[1]=='durable' and r[3]==7 and r[4]=='source-stale');row[4]='apply'
            else:
                row=next(r for r in altered['decisions'] if r[1]=='durable' and r[4]=='apply')
                if label=='wrong-target':row[5]='ns=1;i=999999'
                elif label=='revision':row[6]+=1
                else:row[4]='replay'
        try:verify(source,altered)
        except AssertionError:mutations[label]=True
        else:mutations[label]=False
    result['controls']=mutations
    result['audit_s']=time.perf_counter()-start
    result['receipt_sha256']=hashlib.sha256((out/'receipt.json').read_bytes()).hexdigest()
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    assert all(mutations.values())
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('assets',type=Path);a.add_argument('out',type=Path);p=a.parse_args();main(p.assets,p.out)
