"""Independent canonical policy and injection census."""
import collections,copy,json,pathlib,sys
from tools.x218_prepare import blob,sha
from tools.x215_audit import run as policy_audit
def verify(r,item,label):
    target={'valid':'valid','duplicate':'duplicate'}.get(label['variant'],'reject')
    return r['id']==item['id'] and r['position']==label['position']==item['position'] and r['status']==target and r['output_index']==(label['position'] if target=='valid' else None) and r['input_sha256']==sha(blob(item))
def run(ref,prep,seq,a,b,out):
    items={x['id']:x for x in json.loads((prep/'visible.json').read_bytes()) if x['envelope'] is not None};labels=json.loads((prep/'labels.json').read_bytes())
    rr=json.loads((a/'acceptance.json').read_bytes());assert len(rr)==len(items)==len(labels) and {r['id'] for r in rr}==set(items)==set(labels)
    counts=collections.Counter();errors=0
    for r in rr:
        k=r['id'];v=labels[k]['variant'];counts[v+'/'+r['status']]+=1;errors+=not verify(r,items[k],labels[k])
    raw=(a/'receipts.json').read_bytes();exact=raw==(seq/'receipts.json').read_bytes();rep=raw==(b/'receipts.json').read_bytes() and (a/'acceptance.json').read_bytes()==(b/'acceptance.json').read_bytes()
    policy_audit(ref,a,b,out.with_name('policy-audit.json'));p=json.loads(out.with_name('policy-audit.json').read_text())
    can=next(r for r in rr if labels[r['id']]['variant']=='valid');rej=next(r for r in rr if labels[r['id']]['variant']=='wrong_role')
    ctr=[]
    for key,val in [('id','bad'),('position',-1),('status','reject'),('output_index',None),('input_sha256','0'*64)]:
        r=copy.deepcopy(can);r[key]=val;ctr.append(not verify(r,items[can['id']],labels[can['id']]))
    r=copy.deepcopy(rej);r['status']='valid';r['output_index']=r['position'];ctr.append(not verify(r,items[rej['id']],labels[rej['id']]))
    rejected=sum(counts[k+'/reject'] for k in ('wrong_role','stale','mention','tamper'));duplicates=counts['duplicate/duplicate']
    gates={'exact_canonical':exact and all(p['gates'].values()),'invalids':rejected==448 and duplicates==112 and errors==0,'integrity':rep and all(ctr)}
    obj={'gates':gates,'gate_pass':all(gates.values()),'canonical_receipts':len(json.loads(raw)),'acceptance_receipts':len(rr),'counts':dict(counts),'errors':errors,'invalid_rejected':rejected,'duplicates_suppressed':duplicates,'controls_rejected':sum(ctr),'repeat_exact':rep,'baseline_bytes_exact':exact,'policy_counts':p['counts'],'policy_controls_rejected':p['controls_rejected']}
    out.write_text(json.dumps(obj,indent=2)+'\n');print(json.dumps(obj,indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
