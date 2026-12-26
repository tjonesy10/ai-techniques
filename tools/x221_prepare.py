"""Generate synthetic MAC-signed event receipts, labels held separately."""
import collections,hashlib,hmac,json,pathlib,sys,copy
from tools.x218_prepare import blob,sha
OWNER={'supplier_onboarding':'procurement','payment_cleanup':'payables','risk_audit':'risk'}
KEYS={r:hashlib.sha256(('X221 synthetic fixture secret only:'+r).encode()).digest() for r in ('procurement','payables','risk','vendor','case_manager','unrelated')}
def issuer(e):
    return 'vendor' if e['kind']=='fact_received' else 'case_manager' if e['kind']=='closure_confirmed' else OWNER[e['family']]
def sign(envelope):return hmac.new(KEYS[envelope['issuer']],blob(envelope),hashlib.sha256).hexdigest()
def run(ref,excluded1,excluded2,manifest,out):
    m=json.loads(manifest.read_text());vr=(ref/'visible.json').read_bytes();tr=(ref/'expected.json').read_bytes()
    assert sha(vr)==m['visible_sha256'] and sha(tr)==m['reference_sha256']
    assert [sha(p.read_bytes()) for p in (excluded1,excluded2)]==m['excluded_selection_sha256']
    blocked={e['position'] for p in (excluded1,excluded2) for e in json.loads(p.read_text())};assert len(blocked)==224
    visible=json.loads(vr);truth=json.loads(tr);by=collections.defaultdict(list);families={};seed=None
    for i,(row,record) in enumerate(zip(visible,truth,strict=True)):
        if row['seed']!=seed:seed=row['seed'];families={}
        if row['class']=='report_cutoff':continue
        e=record['event'];prior=families.get(e['case'])
        if row['class']=='email' and i not in blocked:by[e['kind']].append((sha(blob(['X221',seed,row['day'],i])),i,row,e,prior))
        if e['kind']=='workstream_opened':families[e['case']]=e['family']
    inputs=[];targets={};selected=[]
    names=('valid','framed','forged','wrong_role','stale','replay','mention','display_tamper','event_tamper','wrong_case')
    assert len(by)==7 and all(len(v)>=16 for v in by.values())
    for kind,vals in sorted(by.items()):
        for _,i,row,e,prior in sorted(vals,key=lambda x:x[0])[:16]:
            selected.append({'position':i,'kind':kind})
            anchor=sha(blob(['state',i,row['day'],row['seed'],e['case'],prior]));nonce=sha(blob(['nonce',i]))
            for n,variant in enumerate(names):
                key=sha(blob([i,n,'X221']))[:24];display=copy.deepcopy(row)
                current={'case':e['case'],'family':e['family'],'state_digest':anchor,'policy_epoch':7,'consumed':[]}
                env={'issuer':issuer(e),'event':copy.deepcopy(e),'scope':'assertion','state_digest':anchor,'policy_epoch':7,'nonce':nonce,'body_sha256':sha(display['body'].encode())}
                if variant=='framed':
                    display['body']='Confirmed current status: "'+row['body']+'"';env['body_sha256']=sha(display['body'].encode())
                if variant=='wrong_role':env['issuer']='unrelated'
                if variant=='stale':env['state_digest']='a'*64
                if variant=='replay':current['consumed']=[nonce]
                if variant=='mention':env['scope']='mention'
                if variant=='wrong_case':env['event']['case']='OBL-WRONG'
                mac=sign(env)
                if variant=='forged':mac='0'*64
                if variant=='display_tamper':display['body']+=' This text was modified after signing.'
                if variant=='event_tamper':env['event']['case']='OBL-TAMPER'
                inputs.append({'id':key,'row':display,'known':{e['case']:prior} if prior else {},'envelope':env,'tag':mac,'current':current})
                targets[key]={'variant':variant,'kind':kind,'expected':e if n<2 else None,'position':i}
    assert len(selected)==112 and not blocked&{e['position'] for e in selected}
    inputs.sort(key=lambda x:x['id']);out.mkdir(parents=True,exist_ok=False)
    (out/'visible.json').write_text(json.dumps(inputs,sort_keys=True)+'\n')
    (out/'truth.json').write_text(json.dumps(targets,sort_keys=True)+'\n')
    (out/'selection.json').write_text(json.dumps(selected,indent=2)+'\n')
    (out/'fixture-keys.json').write_text(json.dumps({k:v.hex() for k,v in KEYS.items()},sort_keys=True)+'\n')
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
