"""Independent chain and durable receipt reconstruction."""
import collections,copy,hashlib,hmac,json,pathlib,sys
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def hs(x):return hashlib.sha256(enc(x)).hexdigest()
def reconstruct(source,keys):
    e=copy.deepcopy(source['envelope']);r=source['current']['state_digest'];out=[]
    for i in (1,2):
        nonce=hs([source['id'],i]);e['nonce']=nonce;e['state_digest']=r
        tag=hmac.new(keys[e['issuer']],enc(e),hashlib.sha256).hexdigest();payload=hs([e,tag,source['row']['body']]);r=hs([r,e])
        out.append((nonce,payload,enc({'nonce':nonce,'payload':payload,'root':r}).decode()))
    return {'root':r,'log':sorted([list(x[:2]) for x in out]),'receipts':sorted([list(x) for x in out])},out
def valid(r,source,keys):
    target,expected=reconstruct(source,keys)
    return r['exit']==93 and r['final']==target and r['first']==r['again']==expected[0][2] and r['second']==expected[1][2] and r['tampered_nonce']=='reject' and r['stale']=='reject'
def run(prep,source,out):
    data={x['id']:x for x in json.loads((prep/'visible.json').read_text())};keys={k:bytes.fromhex(v) for k,v in json.loads((prep/'fixture-keys.json').read_text()).items()};rs=json.loads((source/'receipts.json').read_text())
    assert len(rs)==128 and len({(r['id'],r['mode'],r['cut']) for r in rs})==128
    groups=collections.defaultdict(collections.Counter)
    for r in rs:
        g=groups[r['mode']+'/'+str(r['cut'])];g['rows']+=1;g['exact']+=valid(r,data[r['id']],keys);g['log_rows']+=len(r['final']['log']);g['receipt_rows']+=len(r['final']['receipts']);g['first_ack']+=r['first'] not in ('reject','incomplete');g['second_ack']+=r['second'] not in ('reject','incomplete')
    r=next(r for r in rs if r['mode']=='atomic')
    assert valid(r,data[r['id']],keys)
    controls=[]
    for name,val in [('first','fake'),('again','fake'),('second','reject'),('tampered_nonce','fake'),('stale','fake')]:
        b=copy.deepcopy(r);b[name]=val;controls.append(not valid(b,data[b['id']],keys))
    b=copy.deepcopy(r);b['final']['root']='bad';controls.append(not valid(b,data[b['id']],keys))
    atomic=sum(g['exact'] for k,g in groups.items() if k.startswith('atomic/'));split=sum(g['exact'] for k,g in groups.items() if k.startswith('split/'))
    gates={'atomic_all':atomic==64,'controls':all(controls),'actual_exits':all(r['exit']==93 for r in rs),'split_difference':split<64}
    obj={'gates':gates,'gate_pass':all(gates.values()),'scenarios':len(rs),'actual_exits':sum(r['exit']==93 for r in rs),'atomic_exact':atomic,'split_exact':split,'controls_rejected':sum(controls),'strata':{k:dict(v) for k,v in sorted(groups.items())},'receipt_sha256':hashlib.sha256((source/'receipts.json').read_bytes()).hexdigest()}
    out.write_text(json.dumps(obj,indent=2)+'\n');print(json.dumps(obj,indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
