"""Independent exact dense projection/reference audit for X145."""
import argparse,hashlib,json,math
from pathlib import Path
import numpy as np

ARMS=('scalar2','scalar3','scalar4','dense-residual','d-residual','p-residual')
H=np.array([[(-1)**((i&j).bit_count()%2) for j in range(64)] for i in range(64)])/8
CENTERS={2:np.array([-1.51,-.45,.45,1.51])/8,3:np.array([-2.152,-1.344,-.756,-.245,.245,.756,1.344,2.152])/8,4:np.linspace(-2.8125,2.8125,16)/8}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def probs(z):
    a=np.exp(z-z.max());return a/np.sum(a)
def value(z,exact,p,o,v,bytes_,op):
    pp=probs(z)
    return dict(logit_rmse=float(np.sqrt(np.mean(np.square(z-exact)))),tv=float(np.sum(abs(pp-p))/2),top=int(np.argmax(z)==np.argmax(p)),rel_l2=float(np.sqrt(np.sum((pp@v-o)**2))/max(np.sqrt(np.sum(o**2)),1e-12)),key_bytes=bytes_,operator_bytes=op)
def expected(q,K,V,p,o,row,seed):
    length,l,h=row['length'],row['layer'],row['head']
    rot=np.random.Generator(np.random.PCG64(np.random.SeedSequence([145,seed,l,h]))).choice([-1,1],size=64)
    r=np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed,64,64,l,h])))
    I=sorted(r.choice(64,size=64,replace=False));s=r.choice([-1,1],size=64);g=r.standard_normal(64);perm=r.permutation(64);S=r.standard_normal((64,64))
    nonce=int(hashlib.sha256(row['id'].encode()).hexdigest()[:8],16)
    noise=np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed,l,h,length,nonce]))).standard_normal((length,64))
    norm=np.sqrt(np.einsum('ij,ij->i',K,K)).astype(np.float32).astype(np.float64)
    R=H*rot;X=(K/np.where(norm>0,norm,1.)[:,None])@R.T
    Z=K@q/8;out={}
    for b,code in CENTERS.items():
        # bins from center midpoints, lower-index tie convention
        edges=(code[1:]+code[:-1])/2
        idx=np.searchsorted(edges,X,side='left')
        # Mathematical packed byte census, independent of candidate unpack.
        a=(code[idx]@R)*norm[:,None]
        out['scalar'+str(b)]=value(a@q/8,Z,p,o,V,length*(8*b+4),64+8*len(code))
        if b==2:base=a
    E=K-base;rn=np.sqrt(np.einsum('ij,ij->i',E,E)).astype(np.float32).astype(np.float64)
    transforms={'dense-residual':S,'d-residual':(8*H[I]*g)@(H*s),'p-residual':(8*H[I]*g)@(H*s)[perm]}
    for arm,T in transforms.items():
        keys=E@T.T;qq=T@q;c=math.sqrt(math.pi/2)/512
        if arm=='d-residual':keys+=rn[:,None]*noise;c*=math.sqrt(2)
        z=base@q/8+c*(np.where(keys>=0,1.,-1.)@qq)*rn
        op={'dense-residual':32768,'d-residual':1088,'p-residual':1600}[arm]+96
        out[arm]=value(z,Z,p,o,V,length*32,op)
    return out
def check(r,e,key):
    assert tuple(r[k] for k in ('id','length','layer','head','seed','arm'))==key
    for k,x in e.items():
        if k in ('key_bytes','operator_bytes','top'):assert r[k]==x,(key,k,r[k],x)
        else:assert abs(r[k]-x)<=1e-8,(key,k,r[k],x)
    assert r['seconds']>=0
def main(traces,cases,results):
    m=json.loads((traces/'manifest.json').read_text());case=json.loads(cases.read_text())
    assert m['case_sha256']==sha(cases) and m['model_sha256']==case['model_sha256']
    expected_keys=[(c['id'],n,l,h) for n in (128,512,1024) for c in case['cases'][str(n)] if c['kind']=='text' for l in (0,14,29) for h in range(3)]
    assert [(r['id'],r['length'],r['layer'],r['head']) for r in m['rows']]==expected_keys and len(expected_keys)==162
    data={};count=controls=0;maxerr=[0.,0.]
    lines=iter(results.open())
    for row in m['rows']:
        filename=traces/row['filename'];assert sha(filename)==row['sha256']
        with np.load(filename) as n:q,K,V,p,o=(n[a].astype(np.float64) for a in ('q','k','v','p','o'))
        assert q.shape==(64,) and K.shape==V.shape==(row['length'],64) and p.shape==(row['length'],) and o.shape==(64,)
        exact=probs(K@q/8);e1=float(np.max(abs(exact-p)));e2=float(np.max(abs(exact@V-o)))
        assert e1<=1e-5 and e2<=1e-4 and abs(e1-row['native_prob_max_error'])<1e-12 and abs(e2-row['native_output_max_error'])<1e-12
        maxerr=[max(maxerr[0],e1),max(maxerr[1],e2)]
        for seed in range(145000,145008):
            expect=expected(q,K,V,p,o,row,seed)
            for arm in ARMS:
                r=json.loads(next(lines));key=tuple(row[k] for k in ('id','length','layer','head'))+(seed,arm)
                check(r,expect[arm],key);count+=1
                if not controls:
                    for k,val in [('seed',seed+8),('layer',100),('tv',999.),('top',3),('key_bytes',0),('operator_bytes',0)]:
                        try:check({**r,k:val},expect[arm],key)
                        except AssertionError:controls+=1
                        else:raise AssertionError('accepted corruption')
                data.setdefault((row['length'],row['layer'],arm),[]).append(r)
    assert next(lines,None) is None and controls==6
    summary={}
    for n in (128,512,1024):
        for l in (0,14,29):
            s={}
            for arm in ARMS:
                rows=data[n,l,arm];assert len(rows)==144
                s[arm]={k:float(np.mean([r[k] for r in rows])) for k in ('logit_rmse','tv','top','rel_l2','key_bytes','operator_bytes','seconds')}
                s[arm]['n']=len(rows)
            for arm in ARMS:
                a=s[arm];a['absolute_gate']=a['top']>=.90 and a['tv']<=.05
                if arm.endswith('residual'):
                    b=s['scalar3'];c=s['scalar2'];d=s['scalar4']
                    a['gates']={'tv_vs2':a['tv']<=.90*c['tv'],'tv_vs3':a['tv']<=1.1*b['tv'],'l2_vs3':a['rel_l2']<=1.1*b['rel_l2'],'top_vs3':a['top']>=b['top']-.05,'bytes':a['key_bytes']<=1.15*b['key_bytes'] and a['key_bytes']<=d['key_bytes'],'operator':arm=='dense-residual' or a['operator_bytes']<=.25*s['dense-residual']['operator_bytes']}
            summary[f'{n}-{l}']=s
    print(json.dumps(dict(rows=count,trace_count=len(m['rows']),trace_manifest_sha256=sha(traces/'manifest.json'),receipt_sha256=sha(results),native_max_error=maxerr,corruptions_rejected=controls,metrics=summary),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('traces','cases','results'):p.add_argument(k,type=Path)
    a=p.parse_args();main(a.traces,a.cases,a.results)
