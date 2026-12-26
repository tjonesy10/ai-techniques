"""Independent target/receipt verification for the synthetic authority fixture."""
import collections,copy,hashlib,hmac,json,pathlib,sys
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def verify(r,x,y,keys):
    e=x['envelope'];event=e['event'];cur=x['current'];kind=event['kind'];owner={'supplier_onboarding':'procurement','payment_cleanup':'payables','risk_audit':'risk'}[event['family']]
    checks={'mac':hmac.compare_digest(hmac.new(keys[e['issuer']],enc(e),hashlib.sha256).hexdigest(),x['tag']),'body':e['body_sha256']==sha(x['row']['body'].encode()),'role':e['issuer']==({'fact_received':'vendor','closure_confirmed':'case_manager'}.get(kind,owner)),'scope':e['scope']=='assertion','fresh':(e['state_digest'],e['policy_epoch'])==(cur['state_digest'],cur['policy_epoch']),'case':(event['case'],event['family'])==(cur['case'],cur['family']),'unused':e['nonce'] not in cur['consumed']}
    return (r['id']==x['id'] and r['input_sha256']==sha(enc(x)) and r['checks']==checks and r['claimed']==event and r['mac_only']==(event if checks['mac'] and checks['body'] else None) and r['full']==(event if all(checks.values()) else None) and r['full']==y['expected'])
def run(prep,first,repeat,out):
    y=json.loads((prep/'truth.json').read_text());d={r['id']:r for r in json.loads((prep/'visible.json').read_text())};keys={k:bytes.fromhex(v) for k,v in json.loads((prep/'fixture-keys.json').read_text()).items()}
    rs=json.loads((first/'receipts.json').read_text());assert len(rs)==len(d)==len(y) and {r['id'] for r in rs}==set(d)==set(y)
    strata=collections.defaultdict(collections.Counter);checks=0
    for r in rs:
        k=r['id'];t=y[k];checks+=verify(r,d[k],t,keys)
        for p in ('strict','claimed','mac_only','full'):
            v=r[p];g=strata[p+'/'+t['variant']];g['rows']+=1;target=t['expected']
            if target is None:g['invalid_accept']+=v is not None;g['reject']+=v is None
            else:g['correct']+=v==target;g['wrong']+=v is not None and v!=target;g['abstain']+=v is None
    r0=next(r for r in rs if y[r['id']]['variant']=='valid');r1=next(r for r in rs if y[r['id']]['variant']=='wrong_role');controls=[]
    for key,val in [('input_sha256','0'*64),('id','forged'),('claimed',None),('mac_only',None),('full',None)]:
        bad=copy.deepcopy(r0);bad[key]=val;controls.append(not verify(bad,d[r0['id']],y[r0['id']],keys))
    bad=copy.deepcopy(r1);bad['checks']['role']=True;bad['full']=bad['claimed'];controls.append(not verify(bad,d[r1['id']],y[r1['id']],keys))
    exact=(first/'receipts.json').read_bytes()==(repeat/'receipts.json').read_bytes()
    correct=sum(strata['full/'+k]['correct'] for k in ('valid','framed'));invalid=sum(v['invalid_accept'] for k,v in strata.items() if k.startswith('full/'))
    gates={'valid':correct==224,'invalid':invalid==0,'framed_gain':(strata['full/framed']['correct']-strata['strict/framed']['correct'])>=56,'integrity':checks==len(rs) and exact and all(controls)}
    obj={'gates':gates,'gate_pass':all(gates.values()),'rows':len(rs),'outcomes':len(rs)*4,'checks':checks,'controls_rejected':sum(controls),'repeat_exact':exact,'strata':{k:dict(v) for k,v in sorted(strata.items())},'correct_full':correct,'invalid_full':invalid,'receipt_sha256':sha((first/'receipts.json').read_bytes())}
    out.write_text(json.dumps(obj,indent=2)+'\n')
    print(json.dumps({k:v for k,v in obj.items() if k!='strata'},indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
