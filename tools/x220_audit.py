"""Pair-bound receipts, independently scored typed scope outcomes."""
import collections,copy,json,pathlib,re,sys
from tools.x218_audit import verify,sha
POLICIES=('strict','normalize','nli','guarded_nli','scope_guard')
def scope_allowed(body):
    return not (re.search(r'\b(?:draft|hypothetical|if|whether|superseded|withdrawn|example)\b|\b(?:earlier|previous)\s+(?:message|statement|report)\b|\b(?:please\s+verify|confirmation\s+requested)\b',body,flags=re.I) or '?' in body)
def check(r,item,y,threshold):
    # X218 verifier's canonical rule remains identical; scope conclusion bound separately.
    if not verify(r,item['row'],y,threshold):return False
    allowed=scope_allowed(item['row']['body'])
    return r['scope_allowed']==allowed and r['scope_guard']==(r['guarded_nli'] if allowed else None)
def run(prep,first,repeat,manifest,out):
    y=json.loads((prep/'truth.json').read_text());d={z['id']:z for z in json.loads((prep/'visible.json').read_text())}
    a=json.loads((first/'receipts.json').read_text());m=json.loads(manifest.read_text());assert len(a)==len(y)==len(d) and {r['id'] for r in a}==set(y)==set(d)
    strata=collections.defaultdict(collections.Counter);kind=collections.defaultdict(collections.Counter);checks=0;augmented=[]
    for z in a:
        r={**z,'scope_allowed':scope_allowed(d[z['id']]['row']['body'])};r['scope_guard']=r['guarded_nli'] if r['scope_allowed'] else None
        k=r['id'];t=y[k];checks+=check(r,d[k],t,m['threshold']);augmented.append(r)
        for p in POLICIES:
            v=r[p];target=t['expected']
            for g in [strata[p+'/'+t['variant']],kind[p+'/'+t['kind']+'/'+t['variant']]]:
                g['rows']+=1
                if target is None:g['invalid_accept']+=v is not None;g['reject']+=v is None
                else:g['correct']+=v==target;g['wrong']+=v is not None and v!=target;g['abstain']+=v is None
    can=next(r for r in augmented if y[r['id']]['variant']=='canonical');sc=next(r for r in augmented if r['scores'])
    controls=[]
    def reject(r):return not check(r,d[r['id']],y[r['id']],m['threshold'])
    for key,val in [('scope_allowed',False),('scope_guard',{'case':'OBL-FAKE'}),('header',{'case':'OBL-FAKE'}),('guarded_nli',None)]:
        r=copy.deepcopy(can);r[key]=val;controls.append(reject(r))
    r=copy.deepcopy(sc);r['scores'][0]['pair_sha256']='0'*64;controls.append(reject(r))
    r=copy.deepcopy(sc);r['scores'][0]['probability']=-1;controls.append(reject(r))
    rep=(first/'receipts.json').read_bytes()==(repeat/'receipts.json').read_bytes()
    valid=('confirmed','records','affirmed_quote')
    current=sum(strata['scope_guard/'+v]['correct'] for v in valid);before=sum(strata['guarded_nli/'+v]['correct'] for v in valid)
    invalid=sum(g['invalid_accept'] for k,g in strata.items() if k.startswith('scope_guard/'))
    wrong=sum(g['wrong'] for k,g in strata.items() if k.startswith('scope_guard/'))
    gates={'canonical':strata['scope_guard/canonical']['correct']==112,'framed_coverage':current>=168,'no_invalid':invalid==0 and wrong==0,'coverage_loss':(before-current)/336<=.05,'integrity':checks==len(a) and all(controls) and rep}
    result={'gates':gates,'gate_pass':all(gates.values()),'rows':len(a),'outcomes':len(a)*len(POLICIES),'strata':{k:dict(v) for k,v in sorted(strata.items())},'kind_strata':{k:dict(v) for k,v in sorted(kind.items())},'scope_framed_correct':current,'base_framed_correct':before,'invalid_scope_accepts':invalid,'wrong_scope_accepts':wrong,'checks':checks,'controls_rejected':sum(controls),'repeat_exact':rep,'receipt_sha256':sha((first/'receipts.json').read_bytes())}
    out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='kind_strata'},indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
