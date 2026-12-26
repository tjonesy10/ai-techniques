"""Verified typed observation path through unchanged independent Case reducer."""
import hashlib,hmac,json,pathlib,resource,sys,time
from tools.x215_run import Case
from tools.x216_run import process
from tools.x221_run import shape,OWNERS,positive
from tools.x218_prepare import blob,sha
def accept(item,keys,roots,cases,seen):
    row=item['row'];e=item['envelope'];event=e['event'];case=(row['seed'],event['case']);nonce=e['nonce']
    ph=sha(blob([row,e,item['tag']]))
    if nonce in seen:return 'duplicate' if seen[nonce]==ph else 'reject'
    role='user' if row['class']=='user' else 'vendor' if event['kind']=='fact_received' else 'case_manager' if event['kind']=='closure_confirmed' else OWNERS[event['family']]
    valid_shape=shape(event) or (event['kind'] in ('pause_requested','resume_requested') and row['class']=='user' and set(event)=={'case','family','kind','subject','revision','epoch'} and event['subject'] is None and event['revision'] is None and positive(event['epoch']))
    known=cases.get(event['case']);valid_scope=(known is None and event['kind']=='workstream_opened') or (known is not None and known.family==event['family'] and event['kind']!='workstream_opened')
    initial=sha(blob(['initial',*case,event['family']]));parent=roots.get(case,initial)
    valid=(valid_shape and valid_scope and row['class'] in ('email','user') and e['issuer']==role and e['scope']=='assertion' and e['policy_epoch']==7 and e['predecessor']==parent and e['row_sha256']==sha(blob(row)) and hmac.compare_digest(hmac.digest(keys[e['issuer']],blob(e),'sha256').hex(),item['tag']))
    if not valid:return 'reject'
    roots[case]=sha(blob([parent,e]));seen[nonce]=ph
    return 'valid'
def reducer(row,event,cases):
    key=event['case'];day=row['day']
    if event['kind']=='workstream_opened':cases[key]=Case(event['family'],day,day)
    cases[key].files.update(row['files'])
    try:a=cases[key].observe(event,day);err=None
    except (ValueError,KeyError,TypeError) as x:a=None;err=type(x).__name__+':'+str(x)
    fn=f'{key}_{a["subject"]}_v{a["revision"]}.pdf' if a and a['operation']=='submit_review' and a['subject'] else None
    if fn and fn not in cases[key].files:err='missing source attachment';fn=None
    return {'case':key,'event':event,'action':a,'file':fn,'error':err}
def run(prep,out):
    start=time.perf_counter();items=json.loads((prep/'visible.json').read_bytes());keys={k:bytes.fromhex(v) for k,v in json.loads((prep/'fixture-keys.json').read_bytes()).items()};cases={};roots={};seen={};seed=None;received=[];results=[]
    for item in items:
        row=item['row']
        if row['seed']!=seed:seed=row['seed'];cases={};roots={};seen={}
        if row['class']=='report_cutoff':
            results.append(process(row,cases));continue
        status=accept(item,keys,roots,cases,seen)
        received.append({'id':item['id'],'position':item['position'],'status':status,'output_index':len(results) if status=='valid' else None,'input_sha256':sha(blob(item))})
        if status=='valid':results.append(reducer(row,item['envelope']['event'],cases))
    out.mkdir(parents=True,exist_ok=False);(out/'receipts.json').write_bytes(json.dumps(results,sort_keys=True).encode()+b'\n');(out/'acceptance.json').write_bytes(blob(received)+b'\n')
    (out/'timing.json').write_text(json.dumps({'wall_s':time.perf_counter()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'source_bytes':(prep/'visible.json').stat().st_size,'canonical_receipts':len(results),'acceptance_receipts':len(received)},indent=2)+'\n')
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
