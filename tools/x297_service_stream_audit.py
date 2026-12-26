"""Independent per-service replay with source-derived reference and digest comparison."""
import argparse,hashlib,json,pickle,copy
from collections import Counter
from pathlib import Path
from tools.x292_mutation import load,fit,choices
from tools.x292_mutation_pins import TRAIN
from tools.x293_mutation_model import MODEL_HASH
from tools.x292_mutation_audit import reference,file
from tools.x295_rolling_state_audit import truth,metrics,validate_state
from tools.x297_service_stream import TEST,previous
from tools.sgd_preflight import preflight
P=('blind','verified_retain','global','schema','candidate','oracle_mask')
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def digest(s):return h(json.dumps(s,sort_keys=True,separators=(',',':')))
def audit(train,test,prev,out):
    expected=preflight(test,TEST,previous(train,prev),min_streams=1000)
    assert json.loads((out/'preflight.json').read_text())==json.loads(json.dumps(expected))
    ref=reference(test,TEST,True)['test'];candidate={r['key']:r for r in load(test,TEST,'test')}
    assert set(ref)==set(candidate)
    data=load(train,TRAIN,'development');H,sm,pm,_=fit([r for r in data if r['split']=='train'])
    assert hashlib.sha256(pickle.dumps((H,sm,pm),protocol=5)).hexdigest()==MODEL_HASH
    schemas={s['service_name']:s for s in file(test/'schema.json',TEST['schema.json'])}
    rows=[json.loads(l) for l in (out/'states.jsonl').read_text().splitlines()];rr={r['key']:r for r in rows};assert len(rr)==len(rows)==4816
    counts=Counter();totals={p:Counter() for p in P};keys=set();example=None
    for name,sha in TEST.items():
        if name=='schema.json':continue
        for d in file(test/name,sha):
            did=d['dialogue_id'];counts['dialogues']+=1
            # Chronological reference, partition by service independently of the runner.
            for ser in sorted(d['services']):
                us=[(i,t,f) for i,t in enumerate(d['turns']) if t['speaker']=='USER' for f in t['frames'] if f['service']==ser]
                if not us:continue
                if len(us)<2:counts['short_streams']+=1;continue
                counts['streams']+=1
                sc=schemas[ser];slots=sorted(x['name'] for x in sc['slots']);intents={i['name']:i for i in sc['intents']}
                i,_,f=us[0];old=truth(f,slots);origin=f'{did}|{i}|{ser}';history={origin}
                states={p:{k:[list(v),origin] for k,v in old.items()} for p in P}
                for j,(i,t,f) in enumerate(us[1:]):
                    key=f'{did}|{i}|{ser}';keys.add(key);history.add(key);r=rr[key];cur=truth(f,slots)
                    changed=[k for k in slots if old[k]!=cur[k]]
                    assert r['file']==name and r['changed']==changed
                    act=f['state']['active_intent'];scope=sorted(set(intents[act]['required_slots']+list(intents[act]['optional_slots']))) if act in intents else slots
                    assert r['scope']==scope
                    k0=f'{did}|{i}';pred=None
                    if k0 in candidate and candidate[k0]['service']==ser:
                        q=choices(candidate[k0],H,sm,pm);p=q['policies']['factorized'];pred=None if p is None else p['value']
                    assert pred==r['pred']
                    correct=False;value=None
                    if pred is not None:
                        slot,a,b=pred;assert ref[k0]['service']==ser and slot in ref[k0]['fields'] and (a,b) in ref[k0]['spans']
                        value=h(t['utterance'][a:b].casefold());correct=pred==ref[k0]['label'];counts['available']+=1;counts['correct_candidates']+=correct
                    assert r['proposal_sha256']==value and r['source_correct']==correct
                    review=(j-int(h('x297-review:'+did+'|'+ser),16))%4==0
                    verdict=('unchanged' if not changed else 'one' if correct else 'unresolved') if review else 'unreviewed'
                    assert (r['reviewed'],r['adjudication'])==(review,verdict)
                    if review:counts['reviews']+=1;counts[verdict+'_reviews']+=1
                    counts['unsupported_changing']+=bool(changed) and (k0 not in ref or ref[k0]['service']!=ser or ref[k0]['label'] is None)
                    counts['after_states']+=1;counts['multi_frame_observations']+=len(t['frames'])>1
                    for policy in P:
                        before=states[policy];new=dict(before)
                        if pred is not None and (policy=='blind' or verdict=='one'):new[pred[0]]=[[value],key]
                        elif policy not in ('blind','verified_retain') and verdict not in ('unchanged','one'):
                            invalidate=slots if policy=='global' else scope if policy=='schema' else ([pred[0]] if pred is not None else scope) if policy=='candidate' else changed
                            new={k:v for k,v in before.items() if k not in invalidate}
                        validate_state(new,new,slots,history)
                        assert r['state_sha256'][policy]==digest(new)
                        m=metrics(new,cur,len(set(before)-set(new)));totals[policy].update(m)
                        if example is None and new:example=copy.deepcopy(new),r['state_sha256'][policy],key
                        states[policy]=new
                    old=cur
    assert keys==set(rr)
    report=json.loads((out/'report.json').read_text());assert dict(counts)==report['inputs'] and {k:dict(v) for k,v in totals.items()}==report['totals']
    sc=totals['schema'];g=totals['global'];vr=totals['verified_retain'];wrong=lambda x:x['wrong_value']+x['wrong_absence']
    gates=dict(zero_wrong=wrong(sc)==0,positive_gain=sc['valid_positive']>=max(g['valid_positive']*1.15,g['valid_positive']+20),positive_recall=sc['valid_positive']>=.20*sc['positive'],fewer_stale=wrong(sc)<wrong(vr))
    good,expected_digest,key=example;assert digest(good)==expected_digest;slot=next(iter(good));controls=0
    for defect in ('wrong_value','wrong_origin','missing','unknown_as_absent','cross_service'):
        a=copy.deepcopy(good)
        if defect=='wrong_value':a[slot][0]=['x'*64]
        elif defect=='wrong_origin':a[slot][1]='later-turn'
        elif defect=='missing':del a[slot]
        elif defect=='unknown_as_absent':a[slot][0]=[] if a[slot][0] else ['a'*64]
        else:a[slot][1]=key+'|other-service'
        assert digest(a)!=expected_digest;controls+=1
    assert keys!=set(list(rr)[:-1]);controls+=1
    result=dict(gates=gates,gate=all(gates.values()),controls=controls,verified_states=len(rows)*len(P),report=report)
    (out/'audit.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--train',type=Path,required=True);p.add_argument('--test',type=Path,required=True);p.add_argument('--previous',type=Path,nargs=6,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.train,a.test,a.previous,a.output)
