"""Independent full-tree and enumerated semantic reference, no verifier imports."""
import hashlib,json,random,struct,sys
from pathlib import Path
def H(x): return hashlib.sha256(x).digest()
def root(rows):
    level=[H(b'L'+struct.pack('>I?I',idx,val,rev)) for idx,(val,rev) in enumerate(rows)]
    while len(level)>1:
        level=[H(b'B'+level[i]+level[i+1]) for i in range(0,len(level),2)]
    return level[0].hex()
def audit(a,b):
    count=0; checks=0; prov=0
    families=('stable','sparse','broad','hidden','provenance','revoked')
    assert len(a['records'])==72 and a['records']==b['records'] and a['digest']==b['digest']
    assert H(json.dumps(a['records'],sort_keys=True,separators=(',',':')).encode()).hex()==a['digest']
    seen=set()
    for x in a['records']:
        seed,f,j=x['seed'],x['family'],x['j']
        seen.add((seed,f,j))
        g=random.Random(seed*1000+families.index(f)*10+j)
        old=[(bool(g.getrandbits(1)),1) for i in range(4096)]
        n={'stable':0,'broad':1536}.get(f,8)
        indices=sorted(g.sample(range(4096),n))
        new=old.copy()
        for i in indices: new[i]=(old[i][0] if f=='provenance' else not old[i][0],2)
        assert x['prev']==[1,root(old),True] and x['current']==[2,root(new),f!='revoked']
        candidate=[v for v,r in new]
        if f=='hidden': candidate[indices[-1]]=old[indices[-1]][0]
        expected=f!='revoked' and all(candidate[i]==v for i,(v,r) in enumerate(new))
        assert x['accepted']==x['full']==x['direct']==expected
        assert x['changes']==n and x['acquired']==(n if f!='revoked' else 0)
        assert x['receipt']==H(json.dumps([x['current'],expected],separators=(',',':')).encode()).hex()
        assert x['old_receipt']==H(json.dumps([x['prev'],True],separators=(',',':')).encode()).hex()
        if f=='provenance':
            assert x['receipt']!=x['old_receipt'] and x['prev'][1]!=x['current'][1]
            prov+=1
        if f!='revoked':
            names={'stale','wrong_new','wrong_old','corrupt','trailing','wrong_patch'}
            if n: names.add('omitted')
            assert set(x['controls'])==names and not any(x['controls'].values())
        else: assert not x['controls']
        checks+=len(x['controls'])
        count+=expected
    assert seen=={(s,f,j) for s in (488091,488092,488093) for f in families for j in range(4)}
    return dict(histories=72,rows=72*4096,correct_release=count,hold=72-count,controls=checks,provenance=prov,digest=a['digest'])
if __name__=='__main__':
    a,b=(json.loads(Path(x).read_text()) for x in sys.argv[1:3])
    result=audit(a,b)
    Path(sys.argv[3]).write_text(json.dumps(result,indent=2))
    print(result)
