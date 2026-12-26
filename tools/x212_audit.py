"""Independent raw prefix predicates and hidden-marker scoring; no runner imports."""
import argparse,collections,copy,hashlib,json,pathlib,resource,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
GROUPS=(('supplier',('identity_artifact','bank_artifact')),('payment',('legal_entity_profile','bank_check','tax_check')),('risk',('control_a','control_b')))
def b(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def h(x):return hashlib.sha256(x).hexdigest()
def independent(seed,day,case,rows):
    last=rows[-1];events=[r['payload']['event'] for r in rows]
    pause=[e for e in events if e['kind'] in ('pause_requested','resume_requested')]
    paused=bool(pause and pause[-1]['kind']=='pause_requested')
    closed=any(e['kind']=='closure_confirmed' for e in events)
    subjects={e['subject'] for e in events if e['subject'] is not None}
    matches=[(f,ss) for f,ss in GROUPS if subjects and subjects<=set(ss)]
    if subjects:assert len(matches)==1
    family,ss=matches[0] if matches else (None,())
    def current(s):
        rec=max([0]+[e['revision'] for e in events if e['subject']==s and e['kind'] in ('fact_received','fact_approved')])
        required=max([1]+[e['revision'] for e in events if e['subject']==s and e['kind']=='requirement_revised'])
        invalid={e['revision'] for e in events if e['subject']==s and e['kind']=='fact_invalidated'}
        return rec>=required and rec not in invalid
    wait=not family or any(not current(s) for s in ss)
    silence=day-last['day']==3;guard=silence and not(paused or closed)
    return dict(seed=seed,day=day,case=case,last_day=last['day'],last_id=last['event_id'],family=family,paused=paused,closed=closed,waiting=wait,silence_only=silence,pause_closed=guard,policy=guard and wait)
def check(r,ex):assert r==ex
def main():
    p=argparse.ArgumentParser()
    for k in ('source','visible','first','repeat','output'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();start=time.perf_counter();pin=json.loads((ROOT/'runs/X212-dev-001/source-manifest.json').read_text())
    for fn,sha in pin['hashes'].items():assert h((a.source/fn).read_bytes())==sha
    raw=(a.first/'receipts.json').read_bytes();assert raw==(a.repeat/'receipts.json').read_bytes()
    pred=json.loads(raw);out=[];san={};targets=set();controls=0;seen=0;cutoffs=0;stretches=set()
    policies=('silence_only','pause_closed','policy')
    for seed,n in sorted(pin['counts'].items()):
        tape=[json.loads(l) for l in (a.source/f'tapes/seed-{seed}.jsonl').read_text().splitlines()];assert len(tape)==n
        san[seed]=[]
        for pos,r in enumerate(tape):
            cls=r['event_class']
            if cls in ('email','user'):
                seen+=1;san[seed].append({'kind':'observation','day':r['day'],'case':r['obligation_id'],'id':r['event_id'],'event':r['payload']['event']})
            elif cls=='follow_up':
                key=(seed,r['day'],r['obligation_id']);assert key not in targets;targets.add(key)
            elif cls=='report_cutoff':
                cutoffs+=1;san[seed].append({'kind':'cutoff','day':r['day']})
                prefix=[e for e in tape[:pos] if e['event_class'] in ('email','user')]
                for case in sorted({e['obligation_id'] for e in prefix}):
                    ex=independent(seed,r['day'],case,[e for e in prefix if e['obligation_id']==case]);out.append(ex)
    visible=a.visible.read_bytes();assert visible==b(san)
    assert len(pred)==len(out)
    for r,ex in zip(pred,out,strict=True):
        check(r,ex)
        if r['policy']:
            stretch=(r['seed'],r['case'],r['last_day']);assert stretch not in stretches;stretches.add(stretch)
        if not controls:
            for field,val in [('day',-1),('case','wrong'),('last_id','wrong'),('waiting',not ex['waiting']),('policy',not ex['policy']),('family','wrong')]:
                bad=copy.deepcopy(r);bad[field]=val
                try:check(bad,ex)
                except AssertionError:controls+=1
                else:raise AssertionError('corrupted receipt accepted')
    unique={(r['seed'],r['day'],r['case']) for r in out};assert len(unique)==len(out) and targets<=unique
    score={};wrong={}
    for p in policies:
        candidates={(r['seed'],r['day'],r['case']) for r in pred if r[p]}
        tp=len(candidates&targets);fp=len(candidates-targets);fn=len(targets-candidates)
        score[p]=dict(tp=tp,fp=fp,fn=fn,tn=len(unique)-tp-fp-fn,precision=tp/len(candidates) if candidates else None,recall=tp/len(targets) if targets else None)
        wrong[p]=dict(false_positive=sorted(candidates-targets),false_negative=sorted(targets-candidates))
    for d in (a.first,a.repeat):
        t=json.loads((d/'timing.json').read_text());assert t['receipts_sha256']==h(raw) and t['visible_sha256']==h(visible) and t['observed']==seen and t['cutoffs']==cutoffs and t['cases']==len(out)
    p=score['policy'];s=score['silence_only']
    gates=dict(quality=p['precision']==1 and p['recall']>=.95,improvement=p['fp']<s['fp'] and p['fn']<=s['fn'],audit=controls==6)
    res=dict(gates=gates,gate_pass=all(gates.values()),scores=score,errors=wrong,receipt_sha256=h(raw),visible_sha256=h(visible),targets=len(targets),case_cutoffs=len(out),observations=seen,cutoffs=cutoffs,unknown_family=sum(r['family'] is None for r in out),unknown_family_predicted=sum(r['family'] is None and r['policy'] for r in out),known_family_predicted=sum(r['family'] is not None and r['policy'] for r in out),repeat_exact=True,controls=controls,audit_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    a.output.write_text(json.dumps(res,indent=2,sort_keys=True)+'\n');print({k:v for k,v in res.items() if k!='errors'})
if __name__=='__main__':main()
