"""Independent source census and receipt verification for balanced trial."""
import argparse, pathlib, json,hashlib,collections,copy,re,math
from tools.x147_audit import validate,load,jl
def main(assets,previous,paths):
    manifest=load('runs/X148-heldout-001/cases.json')
    excluded=set()
    for (k,d),p in zip(manifest['prior_receipts'].items(),previous,strict=False):
        # Verify digests as a set below; dict order in frozen manifest matches caller order.
        assert hashlib.sha256(p.read_bytes()).hexdigest()==d
        obj=load(p);rows=obj['methods']['lexical']['ranked'] if k.startswith('X136:') else obj['rows']
        excluded|={z['id'] for z in rows}
    assert len(excluded)==manifest['excluded_count']
    assert len(previous)==len(manifest['prior_receipts'])
    for f,d in manifest['source_hashes'].items():assert hashlib.sha256((assets/f).read_bytes()).hexdigest()==d
    answers={x['id']:x['ground_truth'] for x in jl(assets/'answers.json')}
    src={};pools={}
    for name,cohort in [('multiple.json','relevant'),('irrelevance.json','irrelevant')]:
        ids=[]
        for x in jl(assets/name):
            ident=x['id'];fns=x['function'];q=x['question']
            if ident in excluded or len(q)!=1 or len(q[0])!=1:continue
            msg=q[0][0]
            if msg.get('role')!='user' or type(msg.get('content')) is not str:continue
            if not (1+(cohort=='relevant')<=len(fns)<=5):continue
            if not all(type(f.get('name')) is str and f['name'] and type(f.get('description')) is str and type(f.get('parameters')) is dict for f in fns):continue
            names={f['name'] for f in fns}
            if len(names)!=len(fns):continue
            target=None
            if cohort=='relevant':
                gt=answers.get(ident,[])
                if len(gt)!=1 or len(gt[0])!=1:continue
                target=list(gt[0])[0]
                if target not in names:continue
            ids.append(ident);src[ident]=(x,target)
        pools[cohort]=sorted(ids,key=lambda i:hashlib.sha256(('X148:'+i).encode()).digest())[:12]
    selected=[(i,c) for pair in zip(pools['relevant'],pools['irrelevant']) for i,c in zip(pair,['relevant','irrelevant'])]
    assert selected==[(x['id'],x['cohort']) for x in manifest['cases']]
    assert len(set(selected))==24
    # Source-order lexical cosine (independent from X142 implementation).
    lex=collections.defaultdict(int)
    for i,c in selected:
        x,target=src[i];q=x['question'][0][0]['content'];bag=lambda s:collections.Counter(re.findall(r'[a-z0-9]+',s.lower()))
        qb=bag(' '.join(q.split()[:48]));norm=lambda b:math.sqrt(sum(v*v for v in b.values()))
        scores=[]
        for f in x['function']:
            name=re.sub(r'[^\w]+|_',' ',re.sub(r'([a-z0-9])([A-Z])',r'\1 \2',f['name']))
            d=bag(name+' '+' '.join(f['description'].split()[:16]));den=norm(qb)*norm(d)
            scores.append(sum(v*d[k] for k,v in qb.items())/den if den else 0)
        k=max(range(len(scores)),key=lambda k:scores[k]);choice=x['function'][k]['name'] if scores[k]>0 else None
        lex[c]+=choice==target
    results=[];rejected=0
    for path in paths:
        r=load(path);results.append(dict(path=str(path.name),arm=r['arm'],**validate(src,selected,r)))
        if r['rows']:
            for field,value in [('id','bad'),('reverse',not r['rows'][0]['reverse']),('target','bad'),('content_sha256','0'*64),('labels',{}),('status','bad')]:
                z=copy.deepcopy(r);z['rows'][0][field]=value
                try:validate(src,selected,z)
                except AssertionError:rejected+=1
                else:raise AssertionError('control accepted')
    print(json.dumps(dict(results=results,rejected=rejected,lexical=dict(lex),excluded=len(excluded)),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('assets',type=pathlib.Path);p.add_argument('previous',nargs=6,type=pathlib.Path);p.add_argument('paths',nargs='+',type=pathlib.Path);a=p.parse_args();main(a.assets,a.previous,a.paths)
