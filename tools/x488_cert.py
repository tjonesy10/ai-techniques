"""Complete local Merkle revision witness; only typed patch to verified prior table."""
import hashlib
import json
import random
import resource
import struct
import sys
import time
from pathlib import Path
N = 4096
SEEDS = (488091, 488092, 488093)
FAMILIES = ("stable", "sparse", "broad", "hidden", "provenance", "revoked")

def h(x):
    return hashlib.sha256(x).digest()

def leaf(i, row):
    v, rev = row
    if type(v) is not bool or type(rev) is not int or not 0 <= rev < 2**32:
        raise ValueError("row")
    return h(b'L'+struct.pack(">I?I", i, v, rev))

def branch(a,b):
    return h(b'B'+a+b)

def tree(rows):
    t = [b'']*(2*N)
    for i,x in enumerate(rows):
        t[N+i] = leaf(i,x)
    for i in range(N-1,0,-1):
        t[i] = branch(t[2*i],t[2*i+1])
    return t

def update(t, changes):
    new = t.copy()
    frontier = {N+i for i in changes}
    for i,row in changes.items():
        new[N+i] = leaf(i,row)
    while frontier and frontier != {1}:
        frontier = {i//2 for i in frontier}
        for j in frontier:
            new[j]=branch(new[2*j],new[2*j+1])
    return new

def issue(a,b,old,changes,n=1):
    if a[n] == b[n]:
        return ['=',a[n].hex()]
    if n>=N:
        i=n-N
        return ['!',list(old[i]),list(changes[i])]
    return ['+', issue(a,b,old,changes,2*n),issue(a,b,old,changes,2*n+1)]

def parse(p,n=1):
    if not isinstance(p,list) or len(p)<2:
        raise ValueError("proof shape")
    tag=p[0]
    if tag=='=' and len(p)==2:
        x=bytes.fromhex(p[1])
        if len(x)!=32 or p[1]!=x.hex(): raise ValueError("digest")
        return x,x,{}
    if tag=='!' and len(p)==3 and n>=N:
        i=n-N
        if not all(isinstance(x,list) and len(x)==2 for x in p[1:]) or p[1]==p[2]:
            raise ValueError("noncanonical leaf")
        return leaf(i,p[1]),leaf(i,p[2]),{i:(tuple(p[1]),tuple(p[2]))}
    if tag=='+' and len(p)==3 and n<N:
        a,b,cs=parse(p[1],2*n)
        c,d,ds=parse(p[2],2*n+1)
        if not cs and not ds: raise ValueError("noncanonical branch")
        return branch(a,c),branch(b,d),cs|ds
    raise ValueError("proof tag")

def verify(blob,prev,cur,old,patch):
    # prev and cur are trusted identities supplied independently of the certificate.
    if not cur[2] or cur[0] != prev[0]+1: return False,0
    try:
        x=json.loads(blob)
        if set(x)!= {'from','to','proof'} or x['from']!=prev[0] or x['to']!=cur[0]:
            return False,0
        a,b,changes=parse(x['proof'])
        if a.hex()!=prev[1] or b.hex()!=cur[1]: return False,0
        if not all(type(i) is int and 0<=i<N and type(v) is bool for i,v in patch.items()):
            return False,0
        for i in changes.keys()|patch.keys():
            was,now=changes.get(i,(old[i],old[i]))
            if was!=old[i] or patch.get(i,old[i][0])!=now[0]:
                return False,len(changes)
        return True,len(changes)
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError):
        return False,0

def encode(p,from_=1,to=2):
    return json.dumps({'from':from_,'to':to,'proof':p},separators=(',',':')).encode()

def fixture(seed,family,j):
    r=random.Random(seed*1000+FAMILIES.index(family)*10+j)
    old=[(bool(r.getrandbits(1)),1) for _ in range(N)]
    k=0 if family=='stable' else 1536 if family=='broad' else 8
    idx=sorted(r.sample(range(N),k))
    change={i:(old[i][0] if family=='provenance' else not old[i][0],2) for i in idx}
    patch={i:v[0] for i,v in change.items() if v[0]!=old[i][0]}
    if family=='hidden': del patch[idx[-1]]
    return old,change,patch

def run():
    records=[]; timing={f:dict(initial=0.,incremental=0.,full=0.,direct=0.) for f in FAMILIES}
    for seed in SEEDS:
        for family in FAMILIES:
            for j in range(4):
                old,ch,patch=fixture(seed,family,j)
                tick=time.process_time()
                a=tree(old)
                prev=(1,a[1].hex(),True)
                timing[family]['initial']+=time.process_time()-tick
                tick=time.process_time()
                b=update(a,ch)
                cur=(2,b[1].hex(),family!='revoked')
                p=issue(a,b,old,ch)
                blob=encode(p)
                accepted,acquired=verify(blob,prev,cur,old,patch)
                receipt=h(json.dumps([cur,accepted],separators=(',',':')).encode()).hex()
                timing[family]['incremental']+=time.process_time()-tick
                tick=time.process_time()
                # Data is the authoritative snapshot, serialized to account for transfer.
                snapshot=json.dumps([ch.get(i,x) for i,x in enumerate(old)],separators=(',',':')).encode()
                rows=json.loads(snapshot)
                root=tree(rows)[1].hex()
                full=cur[2] and root==cur[1] and all(patch.get(i,old[i][0])==row[0] for i,row in enumerate(rows))
                timing[family]['full']+=time.process_time()-tick
                tick=time.process_time()
                direct=cur[2] and all(patch.get(i,x[0])==ch.get(i,x)[0] for i,x in enumerate(old))
                timing[family]['direct']+=time.process_time()-tick
                controls={}
                if cur[2]:
                    def checked(name,z=blob,v=prev,c=cur,q=patch):
                        controls[name]=verify(z,v,c,old,q)[0]
                    wrong='00'*32
                    checked('stale',encode(p,to=1))
                    checked('wrong_new',c=(2,wrong,True))
                    checked('wrong_old',v=(1,wrong,True))
                    checked('corrupt',b'{')
                    checked('trailing',encode(p+['extra']))
                    extra=next(i for i in range(N) if i not in ch)
                    checked('wrong_patch',q=patch|{extra:not old[extra][0]})
                    if ch:
                        bad=dict(ch); del bad[max(ch)]
                        checked('omitted',encode(issue(a,update(a,bad),old,bad)))
                records.append(dict(seed=seed,family=family,j=j,prev=list(prev),current=list(cur),
                    receipt=receipt,old_receipt=h(json.dumps([prev,True],separators=(',',':')).encode()).hex(),
                    accepted=accepted,full=full,direct=direct,changes=len(ch),acquired=acquired,
                    witness_bytes=len(blob),snapshot_bytes=len(snapshot),controls=controls))
    digest=h(json.dumps(records,sort_keys=True,separators=(',',':')).encode()).hex()
    return dict(records=records,digest=digest,timing=timing,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)

if __name__=="__main__":
    result=run()
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2))
    print(result['digest'],result['timing'])
