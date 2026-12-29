"""Numerical stress only, no text labels or model inference."""
import hashlib,struct,math,time,json,gzip
from pathlib import Path
from fractions import Fraction as F
import numpy as np
from tools.x494_head import unpack, sha, exact, upper_sqrt, frac
D=3072
G=64
N=D//G
S=1<<24
I=1<<14
U=S*I
HEAD=struct.Struct('<4sB32sqQ')
META=struct.Struct('<bII')
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'runs/X494-replay-001'
OUT=ROOT/'runs/X495-stress-001'
def ceilroot(n):
    z=math.isqrt(n)
    return z+(z*z<n)
def normbound(v):
    return math.ceil(upper_sqrt(sum(t*t for t in v))*S)
def fit(v,bits):
    lim=(1<<(bits-1))-1
    m=max(map(abs,v))
    e=max(-24,math.ceil(math.log2(float(m)/lim))) if m else -24
    step=F(2)**e
    while m>lim*step:e+=1;step*=2
    assert -24<=e<=8
    q=[round(t/step) for t in v]
    assert max(map(abs,q))<=lim
    return e,q,[t*step for t in q]
def encode(q,bits):
    return bytes((x%256 for x in q)) if bits==8 else bytes((q[i]+7)|((q[i+1]+7)<<4) for i in range(0,G,2))
def build(w,b,rev,kind):
    bits=8 if kind==8 else 4
    p=[];r=[];errors=[]
    for j in range(N):
        v=list(map(frac,w[j*G:(j+1)*G]));e,q,y=fit(v,bits)
        err=[a-z for a,z in zip(v,y)]
        W=normbound(v)
        p.append(META.pack(e,normbound(err),W)+encode(q,bits))
        if kind==44:
            f,k,z=fit(err,4)
            rem=[a-c for a,c in zip(err,z)]
            r.append(META.pack(f,normbound(rem),W)+encode(k,4))
        errors.extend(err)
    qb=round(frac(b)*U);B=math.ceil(abs(frac(b)*U-qb))
    raw=HEAD.pack(b'WSP2',kind,rev,qb,B)+b''.join(p+r)
    return raw+sha(raw),np.array(list(map(float,errors)))
def authenticate(raw,rev,digest):
    if sha(raw)!=digest or sha(raw[:-32])!=raw[-32:]:raise ValueError('digest')
    magic,k,rev0,b,B=HEAD.unpack(raw[:HEAD.size])
    if magic!=b'WSP2' or k not in (4,8,44) or rev0!=rev or B>1:raise ValueError('header')
    size=META.size+(64 if k==8 else 32)
    if len(raw)!=HEAD.size+32+N*size*(2 if k==44 else 1):raise ValueError('size')
    return k,b,B,size
def block(raw,off,bits):
    e,E,W=META.unpack_from(raw,off)
    part=raw[off+META.size:off+META.size+(64 if bits==8 else 32)]
    q=[i if i<128 else i-256 for i in part] if bits==8 else [i-7 for x in part for i in (x&15,x>>4)]
    if not -24<=e<=8 or max(map(abs,q))>(1<<(bits-1))-1:raise ValueError('range')
    return e,E,W,q
def inputq(x):
    if x.shape!=(D,) or not np.all(np.isfinite(x)) or np.max(abs(x))>=2:raise ValueError('input')
    q=np.rint(x*I).astype(np.int64)
    if np.max(abs(q))>=32768:raise ValueError('input')
    return q
def classify(z,B):return 1 if z>B else 0 if z<-B else None
def evalhead(raw,rev,digest,x):
    k,b,B,size=authenticate(raw,rev,digest)
    q=inputq(x)
    z=b;bound=B;norms=[];dots=[]
    for j in range(N):
        a=q[j*G:(j+1)*G];n=ceilroot(int(a@a));norms.append(n)
        e,E,W,c=block(raw,HEAD.size+j*size,8 if k==8 else 4)
        v=int(a@c)<<(e+24);dots.append(v)
        z+=v;bound+=E*n+W*4
    first=classify(z,bound)
    read=HEAD.size+32+N*size
    if first is not None or k!=44:return z,bound,first,read,False
    z=b+sum(dots);bound=B
    for j in range(N):
        a=q[j*G:(j+1)*G]
        e,E,W,c=block(raw,HEAD.size+(N+j)*size,4)
        z+=int(a@c)<<(e+24);bound+=E*norms[j]+W*4
    return z,bound,classify(z,bound),read+N*size,True
def audit_cert(raw,rev,w,b):
    k,qb,B,size=authenticate(raw,rev,sha(raw))
    assert abs(frac(b)*U-qb)<=B
    for j in range(N):
        v=list(map(frac,w[j*G:(j+1)*G]))
        e,E,W,q=block(raw,HEAD.size+j*size,8 if k==8 else 4)
        diff=[a-c*F(2)**e for a,c in zip(v,q)]
        assert sum(a*a for a in diff)<=F(E,S)**2 and sum(a*a for a in v)<=F(W,S)**2
        if k==44:
            f,E,W,q=block(raw,HEAD.size+(N+j)*size,4)
            diff=[a-c*F(2)**f for a,c in zip(diff,q)]
            assert sum(a*a for a in diff)<=F(E,S)**2 and sum(a*a for a in v)<=F(W,S)**2
def vectors(w,b,depth,errors):
    rng=np.random.default_rng(495+depth);v=[]
    for n in (D,64,8):
        for j in range(32):
            x=np.zeros(D);idx=rng.choice(D,n,replace=False);x[idx]=rng.normal(size=n)
            v.append((f'random-{n}',x*.99/np.linalg.norm(x)))
    for sign in (-1,1):
        for margin in (.01,.1,.5,1,2,4):
            for j in range(4):
                x=rng.normal(size=D);x-=w*(x@w)/(w@w);x*=.75/np.linalg.norm(x)
                x+=(sign*margin-b)*w/(w@w)
                if np.linalg.norm(x)>.99:x*=.99/np.linalg.norm(x)
                v.append(('margin',x))
    for sign in (-1,1):
        for j in range(8):
            # alternate 4/8 and global/block, then sparse block/dense
            x=errors[j%4].copy()
            if j>=4:
                offset=(j-4)*G;x[:offset]=0;x[offset+G:]=0
            v.append(('residual',sign*.99*x/np.linalg.norm(x)))
    assert len(v)==160
    return v
def reject(fn):
    try:fn()
    except ValueError:return True
    return False
def main():
    t=time.process_time();res={};receipts=[];mut=0
    for depth in (1,2):
        f=np.load(SRC/f'depth{depth}-reference.npz');w=f['weights'];b=float(f['bias'])
        src=json.loads((SRC/'summary.json').read_text())['results'][str(depth)]
        rev=bytes.fromhex(src['revision'])
        data={};global_heads={};errs=[]
        for k in (4,8):
            raw=(SRC/f'depth{depth}-int{k}.bin').read_bytes()
            digest=bytes.fromhex(src['arms'][str(k)]['artifact_sha256'])
            q,qb,B,prod=unpack(raw,rev,digest);global_heads[k]=(raw,digest,q,qb,B,prod)
            errs.append(w-q*float(prod*I))
        for k in (4,8,44):
            tt=time.process_time();raw,err=build(w,b,rev,k);comp=time.process_time()-tt
            # independent certificate audit, then identical recompile
            audit_cert(raw,rev,w,b);assert build(w,b,rev,k)[0]==raw
            digest=sha(raw);data[k]=(raw,digest,comp);(OUT/f'depth{depth}-block{k}.bin').write_bytes(raw)
            if k!=44:errs.append(err)
            for pos in (0,4,5,HEAD.size,HEAD.size+8,len(raw)-33,len(raw)-1):
                bad=bytearray(raw);bad[pos]^=1
                assert reject(lambda:authenticate(bytes(bad),rev,digest))
                if pos<len(raw)-32:
                    altered=bytes(bad[:-32]);assert reject(lambda:authenticate(altered+sha(altered),rev,digest))
                mut+=1
            assert reject(lambda:authenticate(raw,bytes(32),digest))
            for x in (np.zeros(D-1),np.full(D,np.nan),np.full(D,2.0)):
                assert reject(lambda:evalhead(raw,rev,digest,x))
        vs=vectors(w,b,depth,errs);refs=[exact(x,w,b) for _,x in vs]
        fixed=[]
        for _,x in vs:
            assert sum(frac(v)**2 for v in x)<=F(1)
            p=[round(frac(v)*I) for v in x];assert p==inputq(x).tolist();fixed.append(p)
        rr={}
        for name,k in [('global4',4),('global8',8),('block4',4),('block8',8),('progressive',44)]:
            isglobal=name.startswith('global')
            raw,digest,*_=global_heads[k] if isglobal else data[k]
            def evaluate(x):
                if isglobal:
                    q,qb,B,prod=unpack(raw,rev,digest);p=inputq(x)
                    # Conservative integer norm check for the global unit-ball certificate.
                    if ceilroot(int(p@p))+ceilroot(D)//2+1>I:raise ValueError('norm')
                    z=int(p@q)+qb;scale=int(prod*U)
                    return z*scale,B*scale,classify(z,B),len(raw),False
                return evalhead(raw,rev,digest,x)
            tt=time.process_time();out=[evaluate(x) for _,x in vs];cpu=time.process_time()-tt
            assert out==[evaluate(x) for _,x in vs]
            cats={}
            for i,((cat,x),(z,B,r,read,refined),truth,p) in enumerate(zip(vs,out,refs,fixed)):
                if isglobal:
                    gr=global_heads[k];ind=(sum(int(a)*int(c) for a,c in zip(p,gr[2]))+gr[3])*int(gr[5]*U)
                else:
                    kind,qb,_,size=authenticate(raw,rev,digest);ind=qb
                    for j in range(N):
                        for plane in range(2 if refined else 1):
                            e,_,_,q=block(raw,HEAD.size+(plane*N+j)*size,8 if k==8 else 4)
                            ind+=sum(a*c for a,c in zip(p[j*G:(j+1)*G],q))*(1<<(e+24))
                assert ind==z and abs(truth-F(z,U))<=F(B,U)
                assert r is None or r==int(truth>=0)
                c=cats.setdefault(cat,{'count':0,'released':0,'point_errors':0,'refined':0})
                c['count']+=1;c['released']+=r is not None;c['point_errors']+=int(z>=0)!=int(truth>=0);c['refined']+=refined
                receipts.append(dict(depth=depth,row=i,category=cat,arm=name,reference_sign=int(truth>=0),score=z,bound=B,released=r,read_bytes=read,refined=refined))
            rr[name]=dict(bytes=len(raw),mean_logical_read_bytes=sum(a[3] for a in out)/len(out),cpu_s=cpu,compile_cpu_s=None if isglobal else data[k][2],released=sum(a[2] is not None for a in out),refined=sum(a[4] for a in out),categories=cats)
        res[str(depth)]=rr
    g=[True,True,all(r['block8']['released']>=r['global8']['released']+16 for r in res.values()),all(r['progressive']['released']>=max(r['block8']['released']-8,r['block4']['released']) for r in res.values()),all(r['progressive']['bytes']<=1.30*r['block8']['bytes'] and r['progressive']['mean_logical_read_bytes']<=.90*r['progressive']['bytes'] and r['block4']['bytes']*5<=D*4+4 for r in res.values()),mut==42]
    result=dict(results=res,gates=g,adopt_real_feature_followup=all(g),independent_observations=len(receipts),mutations_rejected=mut,cpu_s=time.process_time()-t)
    (OUT/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    (OUT/'receipts.jsonl.gz').write_bytes(gzip.compress(''.join(json.dumps(r)+'\n' for r in receipts).encode(),mtime=0))
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
