"""Per-service rolling observations on multi-service dialogues, no real writes."""
import argparse,hashlib,json,pickle,resource,time
from pathlib import Path
from collections import Counter
from tools.x292_mutation import load,fit,choices,read,h
from tools.x292_mutation_pins import TRAIN
from tools.x293_mutation_model import MODEL_HASH
from tools.x295_rolling_state import values,state_for,public,metric
from tools.x296_mutation_gate import previous as old_previous,TEST as T6
from tools.sgd_preflight import preflight
from runtime.observation_projection import Fact,Mutation,POLICIES,project
TEST={'dialogues_019.json':'2bf4a842c133c427beb7162408488f39ab04cc8e7178ff51c489b41678652834','dialogues_021.json':'7259172a6ba19f5d065fe95b4ae41755c6ac32cf2fec80fae6d52d94b8a10a1d','dialogues_022.json':'ffed1c89eb5c589c159b70062433e0655c5955ef9f1dd0b3c0e4ddb1db9ac74b','schema.json':'0b4af32e01695aec4788681fe6b22fb7ee908907269f5ac7167d01f4c4132bcb'}
def previous(train,prev):return old_previous(train,prev[:5])+[('X296',prev[5],T6)]
def digest(s):return h(json.dumps(public(s),sort_keys=True,separators=(',',':')))
def groups(d):
    g={}
    for i,t in enumerate(d['turns']):
        if t['speaker']!='USER':continue
        seen=set()
        for f in t['frames']:
            s=f['service']
            if s not in d['services'] or s in seen:raise ValueError('ambiguous service frame')
            seen.add(s);g.setdefault(s,[]).append((i,t,f))
    return g
def run(train,test,prev,out):
    t=time.perf_counter();c=time.process_time();out.mkdir(parents=True,exist_ok=True)
    pre=preflight(test,TEST,previous(train,prev),min_streams=1000);assert pre['dialogues']==384
    (out/'preflight.json').write_text(json.dumps(pre,sort_keys=True,indent=2)+'\n')
    source=[(n,d) for n,sha in TEST.items() if n!='schema.json' for d in read(test/n,sha)]
    # All structure checked before fitting, including no repeated service frame per turn.
    allgroups=[(n,d,groups(d)) for n,d in source]
    assert sum(len(stream)-1 for _,_,g in allgroups for stream in g.values() if len(stream)>=2)==4816
    tc=time.process_time();tw=time.perf_counter()
    tr=load(train,TRAIN,'development');H,sm,pm,_=fit([r for r in tr if r['split']=='train'])
    assert hashlib.sha256(pickle.dumps((H,sm,pm),protocol=5)).hexdigest()==MODEL_HASH
    setup=dict(cpu_s=time.process_time()-tc,wall_s=time.perf_counter()-tw)
    proposed={(r['key'],r['service']):r for r in load(test,TEST,'test')}
    schemas={s['service_name']:s for s in read(test/'schema.json',TEST['schema.json'])}
    totals={p:Counter() for p in POLICIES};counts=Counter();rows=[]
    for n,d,g in allgroups:
        did=d['dialogue_id'];counts['dialogues']+=1
        for ser,stream in sorted(g.items()):
            if len(stream)<2:counts['short_streams']+=1;continue
            counts['streams']+=1
            schema=schemas[ser];fields=frozenset(x['name'] for x in schema['slots'])
            i,_,f=stream[0];truth=state_for(f,fields);origin=f'{did}|{i}|{ser}'
            ledgers={p:{k:Fact(v,origin) for k,v in truth.items()} for p in POLICIES}
            offset=int(h('x297-review:'+did+'|'+ser),16)%4
            for pos,(i,turn,frame) in enumerate(stream[1:]):
                key=f'{did}|{i}|{ser}';cur=state_for(frame,fields)
                changed=frozenset(k for k in fields if truth[k]!=cur[k]);counts['after_states']+=1
                it=next((x for x in schema['intents'] if x['name']==frame['state']['active_intent']),None)
                scope=frozenset(set(it['required_slots'])|set(it['optional_slots'])) if it is not None else fields
                r=proposed.get((f'{did}|{i}',ser));prop=None;pred=None;correct=False
                if r is not None:
                    q=choices(r,H,sm,pm);p=q['policies']['factorized']
                    if p is not None:
                        pred=p['value'];slot,a,b=pred;prop=Mutation(slot,h(turn['utterance'][a:b].casefold()),key)
                        correct=pred==r['gold'];counts['available']+=1;counts['correct_candidates']+=correct
                review=pos%4==offset;verdict='unreviewed'
                if review:
                    counts['reviews']+=1
                    verdict='unchanged' if not changed else 'one' if correct else 'unresolved'
                    counts[verdict+'_reviews']+=1
                counts['unsupported_changing']+=bool(changed) and (r is None or r['gold'] is None)
                counts['multi_frame_observations']+=len(turn['frames'])>1
                receipt=dict(key=key,file=n,reviewed=review,adjudication=verdict,pred=pred,proposal_sha256=None if prop is None else prop.value,source_correct=correct,changed=sorted(changed),scope=sorted(scope),state_sha256={})
                for policy in POLICIES:
                    before=set(ledgers[policy]);ledgers[policy]=project(ledgers[policy],fields,policy,prop,verdict,scope,changed)
                    m=metric(ledgers[policy],cur);m['invalidations']=len(before-set(ledgers[policy]));totals[policy].update(m)
                    receipt['state_sha256'][policy]=digest(ledgers[policy])
                rows.append(receipt);truth=cur
    assert counts['after_states']==len(rows)==4816 and counts['streams']==1079
    (out/'states.jsonl').write_text(''.join(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n' for x in rows))
    result=dict(inputs=dict(counts),totals={k:dict(v) for k,v in totals.items()},setup=setup,cpu_s=time.process_time()-c,wall_s=time.perf_counter()-t,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/'report.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--train',type=Path,required=True);p.add_argument('--test',type=Path,required=True);p.add_argument('--previous',type=Path,nargs=6,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.train,a.test,a.previous,a.output)
