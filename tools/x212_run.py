"""Policy worker accepts only sanitized visible observations and cutoff events."""
import argparse,hashlib,json,pathlib,resource,time
FAMILIES={'supplier':('identity_artifact','bank_artifact'),'payment':('legal_entity_profile','bank_check','tax_check'),'risk':('control_a','control_b')}
OWNER={s:f for f,ss in FAMILIES.items() for s in ss}
def blob(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def observe(s,row):
    e=row['event'];kind=e['kind'];subject=e['subject'];rev=e['revision']
    s['last_day']=row['day'];s['last_id']=row['id']
    if kind=='pause_requested':s['paused']=True
    elif kind=='resume_requested':s['paused']=False
    elif kind=='closure_confirmed':s['closed']=True
    if subject is not None:
        family=OWNER[subject];assert s['family'] in (None,family);s['family']=family
        f=s['facts'].setdefault(subject,dict(required=1,received=0,invalid=set()))
        if kind in ('fact_received','fact_approved'):f['received']=max(rev,f['received'])
        elif kind=='requirement_revised':f['required']=max(rev,f['required'])
        elif kind=='fact_invalidated':f['invalid'].add(rev)
def waiting(s):
    if s['family'] is None:return True
    for subject in FAMILIES[s['family']]:
        f=s['facts'].get(subject)
        if f is None or f['received']<f['required'] or f['received'] in f['invalid']:return True
    return False
def decide(seed,day,case,s):
    quiet=day-s['last_day']==3;allowed=quiet and not s['paused'] and not s['closed'];wait=waiting(s)
    return dict(seed=seed,day=day,case=case,last_day=s['last_day'],last_id=s['last_id'],family=s['family'],paused=s['paused'],closed=s['closed'],waiting=wait,silence_only=quiet,pause_closed=allowed,policy=allowed and wait)
def main():
    p=argparse.ArgumentParser();p.add_argument('visible',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    raw=a.visible.read_bytes();tapes=json.loads(raw);out=[];observed=0;cutoffs=0
    for seed,tape in sorted(tapes.items()):
        states={}
        for item in tape:
            if item['kind']=='observation':
                assert set(item)=={'kind','day','case','id','event'}
                state=states.setdefault(item['case'],dict(paused=False,closed=False,family=None,facts={}))
                observe(state,item);observed+=1
            else:
                assert item['kind']=='cutoff' and set(item)=={'kind','day'};cutoffs+=1
                for case,state in sorted(states.items()):out.append(decide(seed,item['day'],case,state))
            assert time.perf_counter()-start<=60 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<1024**2
    a.output.mkdir(parents=True,exist_ok=True);result=blob(out);(a.output/'receipts.json').write_bytes(result)
    (a.output/'timing.json').write_text(json.dumps(dict(receipts_sha256=sha(result),visible_sha256=sha(raw),observed=observed,cutoffs=cutoffs,cases=len(out),wall_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2)+'\n')
if __name__=='__main__':main()
