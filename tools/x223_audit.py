"""Independently recompute both possible winners and compare persisted receipt."""
import collections,copy,hashlib,hmac,json,pathlib,sys
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def hs(x):return hashlib.sha256(enc(x)).hexdigest()
def targets(x,kind,keys):
    anchor=x['current']['state_digest'];events=[]
    for i in (0,1):
        e=copy.deepcopy(x['envelope']);e['state_digest']=anchor
        body=x['row']['body']
        e['nonce']=hs([x['id'],'A' if i==0 or kind in ('retry','collision') else 'B'])
        if i and kind=='compete':body+=' Alternative observation.'
        if i and kind=='collision':body+=' Different signed observation.'
        if i and kind=='wrong_role':e['issuer']='unrelated'
        e['body_sha256']=hashlib.sha256(body.encode()).hexdigest();tag=hmac.new(keys[e['issuer']],enc(e),hashlib.sha256).hexdigest()
        ph=hs([e,tag,body]);root=hs([anchor,e]);ack=enc({'nonce':e['nonce'],'payload':ph,'root':root}).decode()
        events.append((ack,{'root':root,'log':[[e['nonce'],ph]],'receipts':[[e['nonce'],ph,ack]]}))
    return events
def valid(r,x,keys):
    ev=targets(x,r['kind'],keys);a,b=ev
    if r['exits']!=[0,0]:return False
    if r['kind']=='retry':return r['acks']==[a[0],a[0]] and r['final']==a[1]
    if r['kind']=='wrong_role':return r['acks']==[a[0],'reject'] and r['final']==a[1]
    return (r['acks']==[a[0],'reject'] and r['final']==a[1]) or (r['acks']==['reject',b[0]] and r['final']==b[1])
def run(prep,source,out):
    d={x['id']:x for x in json.loads((prep/'visible.json').read_text())};keys={k:bytes.fromhex(v) for k,v in json.loads((prep/'fixture-keys.json').read_text()).items()};rs=json.loads((source/'receipts.json').read_text())
    assert len(rs)==128 and len({(r['id'],r['kind'],r['mode']) for r in rs})==128
    strata=collections.defaultdict(collections.Counter)
    for r in rs:
        g=strata[r['mode']+'/'+r['kind']];g['rows']+=1;g['exact']+=valid(r,d[r['id']],keys);g['extra_effects']+=len(r['final']['log'])-1;g['acks']+=sum(z!='reject' for z in r['acks'])
    control=next(r for r in rs if r['mode']=='atomic' and r['kind']=='retry');controls=[]
    for k,val in [('acks',['reject','reject']),('exits',[0,1]),('final',{}),('kind','wrong_role')]:
        b=copy.deepcopy(control);b[k]=val;controls.append(not valid(b,d[b['id']],keys))
    for k,val in [('root','fake'),('receipts',[])]:
        b=copy.deepcopy(control);b['final'][k]=val;controls.append(not valid(b,d[b['id']],keys))
    ae=sum(g['exact'] for k,g in strata.items() if k.startswith('atomic/'));pe=sum(g['exact'] for k,g in strata.items() if k.startswith('prevalidated/'))
    gates={'atomic':ae==64,'prevalidated_failure':strata['prevalidated/compete']['exact']==0,'integrity':all(controls),'processes':all(r['exits']==[0,0] for r in rs)}
    result={'gates':gates,'gate_pass':all(gates.values()),'races':len(rs),'child_processes':len(rs)*2,'atomic_exact':ae,'prevalidated_exact':pe,'controls_rejected':sum(controls),'strata':{k:dict(v) for k,v in sorted(strata.items())}}
    out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
