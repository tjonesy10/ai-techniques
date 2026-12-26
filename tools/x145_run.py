"""Packed scalar and residual sketches over verified real attention traces."""
import argparse,hashlib,json,math,resource,time
from pathlib import Path
import numpy as np
from tools.x144_run import fwht

ARMS=("scalar2","scalar3","scalar4","dense-residual","d-residual","p-residual")
CODES={2:np.array([-1.51,-.45,.45,1.51])/8,3:np.array([-2.152,-1.344,-.756,-.245,.245,.756,1.344,2.152])/8,4:np.arange(-2.8125,2.8125+.001,.375)/8}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(indices,b):
    bits=((indices[:,:,None]>>np.arange(b))&1).astype(np.uint8).reshape(indices.shape[0],-1)
    return np.packbits(bits,axis=1,bitorder='little')
def unpack(bits,b):
    symbols=np.unpackbits(bits,axis=1,bitorder='little').reshape(bits.shape[0],64,b)
    return (symbols*(1<<np.arange(b))).sum(-1)
def softmax(z):
    e=np.exp(z-z.max());return e/e.sum()
def calc(z,exact,p,v,o):
    pp=softmax(z);oo=pp@v
    return dict(logit_rmse=float(np.sqrt(np.mean((z-exact)**2))),tv=float(.5*np.abs(pp-p).sum()),top=int(np.argmax(pp)==np.argmax(p)),rel_l2=float(np.linalg.norm(oo-o)/max(np.linalg.norm(o),1e-12)))
def score(q,k,v,ref,output,row,seed):
    l,h=row['layer'],row['head'];n=len(k)
    rot=np.random.default_rng(np.random.SeedSequence([145,seed,l,h])).choice([-1,1],64).astype(np.int8)
    r=np.random.default_rng(np.random.SeedSequence([seed,64,64,l,h]))
    I=np.sort(r.choice(64,64,replace=False));s=r.choice([-1,1],64).astype(np.int8);g=r.normal(size=64);perm=r.permutation(64);S=r.normal(size=(64,64))
    nonce=int(hashlib.sha256(row['id'].encode()).hexdigest()[:8],16)
    noise=np.random.default_rng(np.random.SeedSequence([seed,l,h,row['length'],nonce])).normal(size=(n,64))
    norm=np.linalg.norm(k,axis=1).astype('float32');kunit=k/np.where(norm>0,norm,1)[:,None]
    x=fwht(kunit*rot);exact=k@q/8;rows=[]
    for b in (2,3,4):
        t=time.perf_counter();idx=np.argmin(abs(x[:,:,None]-CODES[b]),axis=-1);pk=pack(idx,b);a=fwht(CODES[b][unpack(pk,b)])*rot*norm[:,None]
        z=a@q/8
        rows.append(dict(arm='scalar'+str(b),key_bytes=pk.nbytes+norm.nbytes,operator_bytes=rot.nbytes+CODES[b].nbytes,seconds=time.perf_counter()-t,**calc(z,exact,ref,v,output)))
        if b==2:base=a;base_bytes=pk.nbytes+norm.nbytes
    residual=k-base;rn=np.linalg.norm(residual,axis=1).astype('float32');joined=np.vstack((q,residual));base_logits=base@q/8
    for arm in ('dense-residual','d-residual','p-residual'):
        t=time.perf_counter()
        if arm=='dense-residual':y=joined@S.T;operator=S.nbytes
        else:
            y=fwht(joined*s)
            if arm=='p-residual':y=y[:,perm]
            y=8*fwht(y*g)[:,I];operator=I.nbytes+s.nbytes+g.nbytes+(perm.nbytes if arm=='p-residual' else 0)
        kproj=y[1:];correction=1.
        if arm=='d-residual':kproj=kproj+rn[:,None]*noise;correction=math.sqrt(2)
        packed=np.packbits(kproj>=0,axis=1,bitorder='little')
        signs=np.unpackbits(packed,axis=1,bitorder='little').astype('float64')*2-1
        z=base_logits+math.sqrt(math.pi/2)*correction*(signs@y[0])*rn/(64*8)
        rows.append(dict(arm=arm,key_bytes=base_bytes+packed.nbytes+rn.nbytes,operator_bytes=operator+rot.nbytes+CODES[2].nbytes,seconds=time.perf_counter()-t,**calc(z,exact,ref,v,output)))
    return rows
def main(traces,out):
    t=time.perf_counter();out.mkdir(exist_ok=True,parents=True);manifest=json.loads((traces/'manifest.json').read_text())
    with (out/'receipt.jsonl').open('w') as f:
        for row in manifest['rows']:
            path=traces/row['filename'];assert sha(path)==row['sha256']
            with np.load(path) as n:
                arrays=[n[a].astype('float64') for a in ('q','k','v','p','o')]
            for seed in range(145000,145008):
                for r in score(*arrays,row,seed):
                    f.write(json.dumps({**{k:row[k] for k in ('id','length','layer','head')},'seed':seed,**r},sort_keys=True,separators=(',',':'))+'\n')
    (out/'timing.json').write_text(json.dumps(dict(wall_s=time.perf_counter()-t,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('traces',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.traces,a.out)
