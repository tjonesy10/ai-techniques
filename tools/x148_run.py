"""Select fresh balanced cases, then drive unchanged native runtime and prompt."""
import argparse,hashlib,json,pathlib
from tools import x147_run as native
MANIFEST=pathlib.Path('runs/X148-heldout-001/cases.json')
PREV=(('X136','receipt_sha256'),('X137','receipt_sha256'),('X138','receipt_sha256'),('X139','receipt_sha256'),('X142','development_receipt_sha256'),('X142','receipt_sha256'))
def choose(assets,previous):
    excluded=set();prior={}
    for idx,((x,key),path) in enumerate(zip(PREV,previous,strict=True)):
        digest=native.sha(path.read_bytes());assert digest==native.read(pathlib.Path(f'runs/{x}-heldout-001/summary.json'))[key]
        prior[f'{x}:{key}']=digest;old=native.read(path)
        rows=old['methods']['lexical']['ranked'] if x=='X136' else old['rows'];excluded.update(r['id'] for r in rows)
    source=native.read(pathlib.Path('runs/X136-heldout-001/assets.json'))
    for name in ('multiple.json','irrelevance.json','answers.json'):assert native.sha((assets/name).read_bytes())==source[name]['sha256']
    answers={r['id']:r['ground_truth'] for r in native.lines(assets/'answers.json')}
    groups=[]
    for kind,name in [('relevant','multiple.json'),('irrelevant','irrelevance.json')]:
        candidates=[]
        for r in native.lines(assets/name):
            if r['id'] in excluded:continue
            f,q=r['function'],r['question']
            if len(q)!=1 or len(q[0])!=1 or q[0][0].get('role')!='user' or not isinstance(q[0][0].get('content'),str):continue
            if not (2 if kind=='relevant' else 1)<=len(f)<=5:continue
            if any(not isinstance(a.get('name'),str) or not a['name'] or not isinstance(a.get('description'),str) or not isinstance(a.get('parameters'),dict) for a in f):continue
            names=[a['name'] for a in f]
            if len(names)!=len(set(names)):continue
            target=None
            if kind=='relevant':
                a=answers.get(r['id'],[])
                if len(a)!=1 or len(a[0])!=1:continue
                target=next(iter(a[0]))
                if target not in names:continue
            candidates.append(dict(id=r['id'],cohort=kind,text=q[0][0]['content'],functions=f,target=target))
        candidates.sort(key=lambda c:hashlib.sha256(('X148:'+c['id']).encode()).hexdigest())
        assert len(candidates)>=12;groups.append(candidates[:12])
    cases=[c for pair in zip(*groups) for c in pair]
    manifest={'cases':[{k:c[k] for k in ('id','cohort')} for c in cases],'prior_receipts':prior,'source_hashes':{k:source[k]['sha256'] for k in ('multiple.json','irrelevance.json','answers.json')},'excluded_count':len(excluded)}
    return manifest,cases
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('assets',type=pathlib.Path);p.add_argument('previous',nargs=6,type=pathlib.Path);p.add_argument('--freeze',action='store_true');p.add_argument('--cache',type=pathlib.Path);p.add_argument('--out',type=pathlib.Path);p.add_argument('--arm',choices=['binary','ternary'])
    a=p.parse_args();m,c=choose(a.assets,a.previous)
    if a.freeze:
        assert not MANIFEST.exists();MANIFEST.write_text(json.dumps(m,indent=2)+'\n')
    else:
        assert m==native.read(MANIFEST)
        native.main(a.cache,a.assets,a.previous[-1],a.out,a.arm,18647,selected_cases=c)
