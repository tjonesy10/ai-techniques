"""Construct synthetic signed structured source events, never policy labels."""
import collections,copy,hashlib,hmac,json,pathlib,sys
from tools.x218_prepare import blob,sha
from tools.x221_prepare import KEYS,issuer
KEYS={**KEYS,'user':hashlib.sha256(b'X224 synthetic user fixture key').digest()}
def sign(e):return hmac.digest(KEYS[e['issuer']],blob(e),'sha256').hex()
def run(ref,excluded,manifest,out):
    m=json.loads(manifest.read_text());vr=(ref/'visible.json').read_bytes();tr=(ref/'expected.json').read_bytes()
    assert sha(vr)==m['visible_sha256'] and sha(tr)==m['reference_sha256']
    assert [sha(p.read_bytes()) for p in excluded]==m['excluded_selection_sha256']
    blocked={x['position'] for p in excluded for x in json.loads(p.read_text())};assert len(blocked)==336
    visible=json.loads(vr);reference=json.loads(tr);by=collections.defaultdict(list)
    for i,(row,y) in enumerate(zip(visible,reference,strict=True)):
        if row['class']=='email' and i not in blocked:by[y['event']['kind']].append((sha(blob(['X224',row['seed'],i])),i))
    selected={i for vals in by.values() for _,i in sorted(vals)[:16]};assert len(selected)==112
    items=[];labels={};roots={}
    for i,(row,y) in enumerate(zip(visible,reference,strict=True)):
        if row['class']=='report_cutoff':items.append({'position':i,'row':row,'envelope':None,'tag':None,'id':sha(blob([i,'cutoff']))[:24]});continue
        e=y['event'];case=(row['seed'],e['case']);parent=roots.get(case,sha(blob(['initial',*case,e['family']])));nonce=sha(blob(['X224',i]))
        envelope={'issuer':'user' if row['class']=='user' else issuer(e),'event':e,'scope':'assertion','policy_epoch':7,'predecessor':parent,'nonce':nonce,'row_sha256':sha(blob(row))}
        def add(variant,r,env,tag):
            k=sha(blob(['X224',i,variant]))[:24];items.append({'position':i,'row':r,'envelope':env,'tag':tag,'id':k});labels[k]={'position':i,'variant':variant}
        if i in selected:
            for v in ('wrong_role','stale','mention','tamper'):
                r=copy.deepcopy(row);env=copy.deepcopy(envelope)
                if v=='wrong_role':env['issuer']='unrelated'
                if v=='stale':env['predecessor']='a'*64
                if v=='mention':env['scope']='mention'
                if v=='tamper':r['body']+=' altered after signing'
                add(v,r,env,sign(env))
        tag=sign(envelope);add('valid',row,envelope,tag);roots[case]=sha(blob([parent,envelope]))
        if i in selected:add('duplicate',row,envelope,tag)
    out.mkdir(parents=True,exist_ok=False)
    (out/'visible.json').write_bytes(blob(items)+b'\n');(out/'labels.json').write_bytes(blob(labels)+b'\n');(out/'selection.json').write_bytes(blob(sorted(selected))+b'\n')
    (out/'fixture-keys.json').write_bytes(blob({k:v.hex() for k,v in KEYS.items()})+b'\n')
if __name__=='__main__':run(pathlib.Path(sys.argv[1]),[pathlib.Path(p) for p in sys.argv[2:5]],pathlib.Path(sys.argv[5]),pathlib.Path(sys.argv[6]))
