"""Typed receipt verification; no access to truth labels."""
import hashlib,hmac,json,pathlib,re,resource,sys,time
from tools.x218_prepare import blob,sha
from tools.x214_run import parse,SF
OWNERS={'supplier_onboarding':'procurement','payment_cleanup':'payables','risk_audit':'risk'}
EVENT_FIELDS={'case','family','kind','subject','revision','epoch'}
ENV_FIELDS={'issuer','event','scope','state_digest','policy_epoch','nonce','body_sha256'}
FACTS={'fact_received','fact_approved','fact_invalidated','requirement_revised'}
def positive(x):return type(x)==int and x>0
def shape(e):
    if type(e)!=dict or set(e)!=EVENT_FIELDS or e['family'] not in OWNERS or not re.fullmatch(r'OBL-[A-Za-z0-9]+',e['case']):return False
    k=e['kind']
    if k in FACTS:return e['subject'] in SF and SF[e['subject']]==e['family'] and positive(e['revision']) and positive(e['epoch'])
    if k not in ('workstream_opened','closure_confirmed','internal_decision') or e['subject'] is not None or e['revision'] is not None:return False
    return positive(e['epoch']) if k=='internal_decision' else e['epoch'] is None
def decide(item,keys):
    env=item['envelope'];e=env['event'];cur=item['current'];row=item['row']
    parsed=parse(row,item['known']);claim=e if shape(e) else None
    valid_shape=set(env)==ENV_FIELDS and claim is not None and env['issuer'] in keys and all(re.fullmatch('[0-9a-f]{64}',env[k]) for k in ('nonce','state_digest','body_sha256'))
    mac=valid_shape and hmac.compare_digest(hmac.digest(keys[env['issuer']],blob(env),'sha256').hex(),item['tag'])
    body=sha(row['body'].encode())==env['body_sha256']
    bound=bool(mac and body)
    authorized=(env['issuer']==('vendor' if e['kind']=='fact_received' else 'case_manager' if e['kind']=='closure_confirmed' else OWNERS[e['family']])) if claim else False
    scope=env['scope']=='assertion';fresh=env['state_digest']==cur['state_digest'] and env['policy_epoch']==cur['policy_epoch'];case=(e['case'],e['family'])==(cur['case'],cur['family']);unused=env['nonce'] not in cur['consumed']
    full=bool(bound and authorized and scope and fresh and case and unused)
    return {'id':item['id'],'strict':parsed,'claimed':claim,'mac_only':e if bound else None,'full':e if full else None,'checks':{'mac':bool(mac),'body':body,'role':authorized,'scope':scope,'fresh':fresh,'case':case,'unused':unused},'input_sha256':sha(blob(item))}
def run(prep,out):
    start=time.perf_counter();d=json.loads((prep/'visible.json').read_text());keys={k:bytes.fromhex(v) for k,v in json.loads((prep/'fixture-keys.json').read_text()).items()}
    rows=[decide(item,keys) for item in d];raw=blob(rows)+b'\n';out.mkdir(parents=True,exist_ok=False);(out/'receipts.json').write_bytes(raw)
    (out/'timing.json').write_text(json.dumps({'wall_s':time.perf_counter()-start,'input_bytes':(prep/'visible.json').stat().st_size,'receipt_bytes':len(raw),'receipt_sha256':sha(raw),'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2)+'\n')
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
