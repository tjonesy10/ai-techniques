"""Independent X111 semantic programs, vectorized partition scoring and receipt audit."""
import argparse,copy,hashlib,itertools,json,random,time
from collections import defaultdict
from pathlib import Path
import numpy as np

D=[(a,b,c) for a in range(-2,3) for b in range(-2,3) for c in range(-2,3)]
I=D.index((0,1,2));C=np.array([1+abs(a)+abs(b)+abs(c) for a,b,c in D])
OPS='ABCDEFGH';P=['passive','uniform','fixed-rich','balance','cost-aware','fragile','narrow']
R=[D.index(x) for x in ((-2,0,1),(2,-1,0),(-2,-2,2),(0,0,0))]
def evaluate(code,s):
    a,b,c=s
    for op in code:
        match op:
            case 'A':a,b,c=c,b,a
            case 'B':a,b,c=sorted([a,b,c])
            case 'C':a,b,c=b,c,a
            case 'D':a,b,c=c,a,b
            case 'E':a,b,c=-a,-b,-c
            case 'F':a,b,c=abs(a),abs(b),abs(c)
            case 'G':a,b,c=a+1,b+1,c+1
            case 'H':a,b,c=2*a,2*b,2*c
            case _:raise AssertionError(op)
    return (a,b,c)
def sig(code):return tuple(evaluate(code,x) for x in D)
def make_family(programs):
    groups=defaultdict(list)
    for code in programs:groups[sig(code)].append(code)
    entries=sorted((min(v),k) for k,v in groups.items())
    names=[n for n,_ in entries];sigs=[s for _,s in entries]
    matrix=np.asarray(sigs,dtype=int).transpose(1,0,2)
    ids=np.empty(matrix.shape[:2],dtype=int);sizes=[]
    for i,row in enumerate(matrix):
        v,inv=np.unique(row,axis=0,return_inverse=True);ids[i]=inv;sizes.append(len(v))
    width=max(sizes);flat=ids+np.arange(len(D))[:,None]*width
    return names,sigs,matrix,flat,width
def recompute(row,truth,family,order):
    pol=row['policy'];budget=row['budget'];names,sigs,matrix,flat,width=family
    mismatch=np.any(matrix[I]!=truth[I],axis=1).astype(int);limit=0 if pol=='fragile' else 1
    active=mismatch<=limit;initial=int(active.sum());used=np.zeros(len(D),dtype=bool);used[I]=True
    cost=checks=0;trace=[]
    while active.sum()>1:
        available=(~used)&(C<=budget-cost)
        if pol=='passive' or not available.any():break
        if pol in ('uniform','fixed-rich'):
            q=next((x for x in order if available[x]),None)
            if q is None:break
        else:
            ids=np.where(available)[0];checks+=len(ids)
            z=mismatch==0;o=(mismatch==1)&active
            zz=np.bincount(flat[:,z].ravel(),minlength=len(D)*width).reshape(len(D),width).max(1)
            oo=np.bincount(flat[:,o].ravel(),minlength=len(D)*width).reshape(len(D),width).max(1)
            gain=4*(int(o.sum())-oo)+(int(z.sum())-zz)
            # All costs integer; exact common denominator (LCM 1..7 = 420).
            value=gain[ids]*(420//C[ids]) if pol!='balance' else gain[ids]
            top=ids[value==value.max()]
            q=int(min(top,key=lambda i:(C[i],i)))
        y=list(truth[q]);k=len(trace)+1
        if row['noisy'] and k==2:y[0]+=1
        mismatch+=np.any(matrix[q]!=y,axis=1)
        active=mismatch<=limit;used[q]=True;cost+=int(C[q])
        trace.append([q,y,int(C[q]),int((mismatch==0).sum()),int(((mismatch==1)&active).sum())])
    remaining=np.flatnonzero(active);selection=names[remaining[0]] if len(remaining)==1 else None
    outcome='abstain' if selection is None else 'correct' if sig(selection)==truth else 'wrong'
    assert cost<=budget
    return {'selection':selection,'initial_candidates':initial,'final_candidates':len(remaining),'query_cost':cost,'queries':len(trace),'query_evaluations':checks,'trace':trace,'outcome':outcome,'corruption_seen':row['noisy'] and len(trace)>=2}
def compare(row,expected):
    for k,v in expected.items():assert row[k]==v,(k,row[k],v)
def audit(out):
    start=time.perf_counter()
    two=[a+b for a in OPS for b in OPS];three=[a+b+c for a in OPS for b in OPS for c in OPS]
    targets=two+sorted(three,key=lambda s:(hashlib.sha256(('X111:'+s).encode()).hexdigest(),s))[:128]
    expanded=make_family(two+three);narrow=make_family(two);ns=set(narrow[1])
    truths={c:sig(c) for c in targets};uniform={}
    for c in targets:
        v=[i for i in range(len(D)) if i!=I];random.Random(int(hashlib.sha256(('X111-order:'+c).encode()).hexdigest()[:16],16)).shuffle(v);uniform[c]=v
    rich=R+sorted((i for i in range(len(D)) if i not in R and i!=I),key=lambda i:(C[i],i))
    rows=json.loads((out/'receipt.json').read_text());expected_keys=set(itertools.product(targets,[False,True],[4,8,16,32],P));seen=set();queries=work=0;corruption_template=None;summary=defaultdict(lambda:defaultdict(int))
    for row in rows:
        key=tuple(row[k] for k in ['target','noisy','budget','policy']);assert key in expected_keys and key not in seen;seen.add(key)
        c,n,b,p=key;truth=truths[c];assert row['inside_narrow']==(truth in ns)
        family=narrow if p=='narrow' else expanded
        order=uniform[c] if p=='uniform' else rich
        expected=recompute(row,truth,family,order);compare(row,expected)
        if p=='cost-aware' and n and row['queries']>=2 and corruption_template is None:corruption_template=(row,expected)
        queries+=row['queries'];work+=row['query_evaluations']
        for stratum in ['all',str(len(c)),('in-narrow' if truth in ns else 'out-narrow')]:
            agg=summary[(p,b,'noisy' if n else 'clean',stratum)]
            agg['n']+=1;agg[row['outcome']]+=1;agg['query_cost']+=row['query_cost'];agg['queries']+=row['queries'];agg['query_evaluations']+=row['query_evaluations'];agg['corruption_seen']+=int(row['corruption_seen'])
    assert seen==expected_keys and corruption_template is not None
    r,x=corruption_template;controls=[]
    for name in ['query','answer','candidate_count','selection','cost','outcome']:
        bad=copy.deepcopy(r)
        if name=='query':bad['trace'][0][0]=(bad['trace'][0][0]+1)%125
        elif name=='answer':bad['trace'][0][1][0]+=1
        elif name=='candidate_count':bad['trace'][0][3]+=1
        elif name=='selection':bad['selection']='ZZ'
        elif name=='cost':bad['query_cost']+=1
        else:bad['outcome']='wrong' if r['outcome']!='wrong' else 'correct'
        try:compare(bad,x)
        except AssertionError:controls.append(name)
        else:raise RuntimeError('corruption accepted '+name)
    missing=seen-{next(iter(seen))}
    assert missing!=expected_keys;controls.append('missing_row')
    a={'outcomes':len(rows),'queries':queries,'query_evaluations':work,'expanded_classes':len(expanded[0]),'narrow_classes':len(narrow[0]),'target_unique':len(set(truths.values())),'controls_rejected':controls,'receipt_sha256':hashlib.sha256((out/'receipt.json').read_bytes()).hexdigest(),'elapsed_s':time.perf_counter()-start}
    (out/'audit.json').write_text(json.dumps(a,indent=2)+'\n')
    (out/'summary.json').write_text(json.dumps({'|'.join(map(str,k)):v for k,v in sorted(summary.items())},indent=2)+'\n')
    print(a)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);z=p.parse_args();audit(z.out)
