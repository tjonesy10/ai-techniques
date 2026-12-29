"""Compile authenticated X493 fitted heads into bounded integer decisions."""
from pathlib import Path
from fractions import Fraction as F
import struct,hashlib,math,json,gzip,sys,time
import numpy as np
D=3072
INPUT=1<<14
BALL=F(1)+F(1,1<<40)
ROOT=Path(__file__).resolve().parents[1]
PRE=ROOT/'runs/X493-heldout-001'
HEADER=struct.Struct('<4sBHiqQ32s')
def sha(b):return hashlib.sha256(b).digest()
def upper_sqrt(f):
    scale=1<<48
    m=math.ceil(f*scale**2)
    k=math.isqrt(m)
    return F(k+(k*k<m),scale)
def frac(x):return F(float(x))
def normsq(x):return sum((frac(v)**2 for v in x),F(0))
def pack(w,b,bits,revision):
    lim=(1<<(bits-1))-1
    exp=math.ceil(math.log2(max(abs(w))/lim))
    step=F(2)**exp; prod=step/INPUT
    q=np.array([round(frac(v)/step) for v in w],dtype=np.int64)
    assert max(abs(q))<=lim
    qb=round(frac(b)/prod)
    diff=sum(((frac(v)-int(i)*step)**2 for v,i in zip(w,q)),F(0))
    qnorm=sum((int(i)*step)**2 for i in q)
    bound=upper_sqrt(diff)*BALL+upper_sqrt(qnorm)*upper_sqrt(F(D,4*INPUT**2))+abs(frac(b)-qb*prod)
    B=math.ceil(bound/prod)
    assert D*INPUT*2*lim+abs(qb)+B<2**63
    payload=q.astype(np.int8).tobytes() if bits==8 else bytes(int(q[i]+7)|int(q[i+1]+7)<<4 for i in range(0,D,2))
    body=HEADER.pack(b'WSP1',bits,D,exp,qb,B,revision)+payload
    return body+sha(body)
def unpack(data,revision,artifact_sha):
    if len(data)<HEADER.size+32 or sha(data)!=artifact_sha or sha(data[:-32])!=data[-32:]:raise ValueError('digest')
    magic,bits,d,exp,b,B,rev=HEADER.unpack(data[:HEADER.size]);payload=data[HEADER.size:-32]
    if magic!=b'WSP1' or bits not in (4,8) or d!=D or rev!=revision or not -128<=exp<=128 or len(payload)!=D*bits//8:raise ValueError('header')
    q=np.frombuffer(payload,dtype=np.int8).astype(np.int64) if bits==8 else np.array([v-7 for byte in payload for v in (byte&15,byte>>4)],dtype=np.int64)
    lim=(1<<(bits-1))-1
    if max(abs(q))>lim or D*INPUT*2*lim+abs(b)+B>=2**63:raise ValueError('range')
    return q,b,B,F(2)**exp/INPUT
def fixed_input(x):
    if x.shape!=(D,) or not np.all(np.isfinite(x)) or normsq(x)>BALL**2:raise ValueError('input domain')
    q=np.rint(x*INPUT).astype(np.int64)
    assert max(abs(q))<2**15
    return q
def infer(x,head):
    q,b,B,_=head;v=int(np.dot(fixed_input(x),q))+b
    return v, (1 if v>B else 0 if v<-B else None)
def exact(x,w,b):return sum((frac(v)*frac(k) for v,k in zip(x,w)),frac(b))
def check_reject(fn):
    try:fn()
    except ValueError:return True
    return False
def main():
    src,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
    m=json.loads((PRE/'manifest.json').read_text())['entries'];s=json.loads((PRE/'summary.json').read_text())
    rec=[json.loads(l) for l in gzip.open(PRE/'receipts.jsonl.gz','rt')]
    train=[i for i,e in enumerate(m) if e['split']=='train' and e['kind']=='primary']
    test=[i for i,e in enumerate(m) if e['split']=='test' and e['kind']=='primary']
    y=np.array([2*m[i]['label']-1 for i in train])
    rows=[];results={}; all_valid=True; mutations=0; repeat=True
    start=time.process_time()
    for depth in ('1','2'):
        raw=(src/f'depth{depth}.tsv').read_bytes();assert sha(raw).hex()==s['timing'][depth]['raw_sha256']
        vs=[]
        for i,l in enumerate(raw.decode().splitlines()):
            fields=l.split('\t');assert fields[0]==m[i]['id'] and fields[1]=='ok'
            v=np.array(fields[6:],dtype='<f4');assert sha(v.tobytes()).hex()==rec[i]['embedding'][depth]['vector_sha256'];vs.append(v)
        assert len(vs)==160
        x=np.array(vs,dtype=np.float64);x=x/np.linalg.norm(x,axis=1)[:,None];mean=x[train].mean(axis=0)
        u,d,vh=np.linalg.svd(x[train]-mean,full_matrices=False);l=s['results'][depth]['lambda']
        w=vh.T@((d/(d*d+l))*(u.T@(y-y.mean())));b=float(y.mean()-mean@w)
        fs=x@w+b;assert max(abs(fs-np.array([r['scores'][depth] for r in rec])))<1e-9
        rev=sha(bytes.fromhex(s['timing'][depth]['checkpoint_sha256'])+depth.encode()+w.astype('<f8').tobytes()+struct.pack('<d',b))
        # Save only learned coefficients (no raw embeddings).
        np.savez(out/f'depth{depth}-reference.npz',weights=w,bias=np.array(b))
        controls=[]
        for margin in (-1e-2,-1e-3,-1e-4,-1e-5,-1e-6,-1e-7,-1e-8,-1e-9,1e-9,1e-8,1e-7,1e-6,1e-5,1e-4,1e-3,1e-2):
            controls.append((margin-b)*w/(w@w))
        vlist=list(x)+controls
        refs=[exact(v,w,b) for v in vlist]
        assert all((refs[i]>=0)==(fs[i]>=0) for i in range(160))
        results[depth]={'reference_correct':sum((refs[i]>=0)==bool(m[i]['label']) for i in test),'fp32_sign_agreement':sum((float(np.float32(b)+np.dot(x[i].astype(np.float32),w.astype(np.float32)))>=0)==(refs[i]>=0) for i in test),'revision':rev.hex(),'arms':{}}
        for bits in (8,4):
            t=time.process_time();artifact=pack(w,b,bits,rev);compile_cpu=time.process_time()-t
            (out/f'depth{depth}-int{bits}.bin').write_bytes(artifact)
            trusted_sha=sha(artifact);head=unpack(artifact,rev,trusted_sha);q,qb,B,prod=head
            assert artifact==pack(w,b,bits,rev);step=prod*INPUT
            # Independent exact rational audit: all input norms, integer dot and actual score error.
            preds=[];cost=time.process_time()
            for i,v in enumerate(vlist):
                z,r=infer(v,head);preds.append((z,r))
            run_cpu=time.process_time()-cost
            for i,(v,(z,r),reference) in enumerate(zip(vlist,preds,refs)):
                p=[round(frac(t)*INPUT) for t in v];independent=sum(int(a)*int(k) for a,k in zip(p,q))+qb
                assert independent==z and normsq(v)<=BALL**2 and abs(reference-z*prod)<=B*prod
                assert r is None or bool(r)==(reference>=0)
                rows.append({'depth':depth,'bits':bits,'row':m[i]['id'] if i<160 else f'control-{i-160}','reference_sign':int(reference>=0),'integer_score':z,'bound':B,'released':r,'source_label':m[i]['label'] if i<160 else None})
            assert preds==[infer(v,head) for v in vlist]
            for p in (0,4,7,HEADER.size,HEADER.size+4,len(artifact)-33,len(artifact)-1,20):
                bad=bytearray(artifact);bad[p]^=1;assert check_reject(lambda:unpack(bytes(bad),rev,trusted_sha));mutations+=1
                body=bytes(bad[:-32])
                # Restoring a checksum-only mutation legitimately reproduces the original bytes.
                if p<len(artifact)-32:assert check_reject(lambda:unpack(body+sha(body),rev,trusted_sha))
                else:assert body+sha(body)==artifact
            assert check_reject(lambda:unpack(artifact,bytes(32),trusted_sha))
            for bad in (np.zeros(D-1),np.full(D,np.nan),np.ones(D)):
                assert check_reject(lambda:infer(bad,head))
            e={'artifact_sha256':trusted_sha.hex(),'bytes':len(artifact),'compression_vs_fp32':(D*4+4)/len(artifact),'bound_real':float(B*prod),'compile_cpu_s':compile_cpu,'guarded_head_cpu_s_including_exact_norm':run_cpu,'test_released':sum(preds[i][1] is not None for i in test),'test_point_sign_mismatch':sum((preds[i][0]>=0)!=(refs[i]>=0) for i in test),'test_wrong_relative_to_label':sum(preds[i][1] is not None and preds[i][1]!=m[i]['label'] for i in test),'all_released':sum(r is not None for z,r in preds[:160]),'controls_released':sum(r is not None for z,r in preds[160:]),'controls_point_mismatch':sum((z>=0)!=(r>=0) for (z,_),r in zip(preds[160:],refs[160:]))}
            results[depth]['arms'][str(bits)]=e
    arms=[r['arms'] for r in results.values()]
    gates=[True,True,all(x['8']['test_released']>=44 for x in arms),all(x['4']['test_released']>=36 for x in arms),all(x['8']['compression_vs_fp32']>=3 and x['4']['compression_vs_fp32']>=6 for x in arms),mutations==32]
    (out/'receipts.jsonl.gz').write_bytes(gzip.compress(''.join(json.dumps(r)+'\n' for r in rows).encode(),mtime=0))
    result={'results':results,'gates':gates,'adopt_representation_only':all(gates),'rational_observations':len(rows),'mutations_rejected':mutations,'cpu_s':time.process_time()-start}
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
