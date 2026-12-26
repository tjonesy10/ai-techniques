"""Independent array-based X112 full decision audit; no bitset candidate imports."""
import argparse,copy,hashlib,itertools,json,random,time
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
try:
    from tools.active_specification_query_audit import D,I,C,OPS,sig,make_family,compare
except ModuleNotFoundError:
    from active_specification_query_audit import D,I,C,OPS,sig,make_family,compare
POLICIES=('expanded1-uniform','expanded1-cost','expanded2-cost','small1-cost','small2-cost','lazy1-guard','lazy2-guard')
def alternative(matrix,q,truth,mask=None):
    subset=matrix[q] if mask is None else matrix[q,mask];v=Counter(tuple(x) for x in subset if tuple(x)!=truth)
    if not v:return None
    return sorted(v,key=lambda x:(-v[x],x))[0]
def recompute(row,truth,small,expanded,order,first,initial_compatible,part_sizes):
    p=row['policy'];limit=2 if '2-' in p else 1;lazy=p.startswith('lazy');is_small=lazy or p.startswith('small')
    fam=small if is_small else expanded;names,sigs,matrix,flat,width=fam
    mismatch=np.any(matrix[I]!=first,axis=1).astype(int)
    history=[(I,first)];used=np.zeros(len(D),dtype=bool);used[I]=True
    spent=work=intersections=paid_errors=fallbacks=0;trace=[];switch=None
    while True:
        active=mismatch<=limit;available=(~used)&(C<=row['budget']-spent);q=None
        if active.sum()>1 and available.any():
            if p=='expanded1-uniform':
                q=next((x for x in order if available[x]),None)
            else:
                ids=np.flatnonzero(available);work+=len(ids);intersections+=int(part_sizes[is_small][ids].sum())*(limit+1)
                gain=np.zeros(len(D),dtype=int)
                for k in range(limit+1):
                    mask=mismatch==k;counts=np.bincount(flat[:,mask].ravel(),minlength=len(D)*width).reshape(len(D),width)
                    gain+=4**k*(int(mask.sum())-counts.max(1))
                val=gain[ids]*(420//C[ids]);top=ids[val==val.max()];q=int(min(top,key=lambda i:(C[i],i)))
        if q is None:
            if lazy and is_small:
                is_small=False;switch=len(trace);fam=expanded;names,sigs,matrix,flat,width=fam
                mismatch=sum((np.any(matrix[i]!=y,axis=1).astype(int) for i,y in history),start=np.zeros(len(names),dtype=int))
                continue
            break
        val=truth[q];err=fall=0
        if row['regime']=='plausible2' and not trace:
            a=alternative(expanded[2],q,val,initial_compatible)
            if a is None:a=alternative(expanded[2],q,val);fall=1
            if a is not None:val=a;err=1
        history.append((q,val));used[q]=True;spent+=int(C[q]);paid_errors+=err;fallbacks+=fall
        mismatch+=np.any(matrix[q]!=val,axis=1);trace.append([q,list(val),int(C[q]),[int((mismatch==k).sum()) for k in range(limit+1)],is_small,err,fall])
    remain=np.where(mismatch<=limit)[0];sel=names[remain[0]] if len(remain)==1 else None
    outcome='abstain' if sel is None else 'correct' if sig(sel)==truth else 'wrong'
    assert spent<=row['budget'] and (not lazy or not is_small)
    return {'selection':sel,'final_candidates':len(remain),'final_bands':[int((mismatch==k).sum()) for k in range(limit+1)],'query_cost':spent,'queries':len(trace),'query_evaluations':work,'partition_intersections':intersections,'switch_at':switch,'paid_errors':paid_errors,'fallbacks':fallbacks,'trace':trace,'outcome':outcome,'initial_observation':list(first),'initial_error':int(first!=truth[I])}
def audit(out):
    st=time.perf_counter();two,three,four=([''.join(t) for t in itertools.product(OPS,repeat=k)] for k in (2,3,4))
    small=make_family(two+three);expanded=make_family(two+three+four);ss=set(small[1])
    sizes={key:np.array([len(np.unique(v,axis=0)) for v in fam[2]]) for key,fam in [(True,small),(False,expanded)]}
    targets=sorted(three,key=lambda c:(hashlib.sha256(('X111:'+c).encode()).hexdigest(),c))[128:256]+sorted(four,key=lambda c:(hashlib.sha256(('X112:'+c).encode()).hexdigest(),c))[:64]
    truths={c:sig(c) for c in targets};orders={};firsts={};masks={}
    for c in targets:
        v=[i for i in range(len(D)) if i!=I];random.Random(int(hashlib.sha256(('X112-order:'+c).encode()).hexdigest()[:16],16)).shuffle(v);orders[c]=v
        t=truths[c][I];a=alternative(expanded[2],I,t);firsts[c]=t if a is None else a;masks[c]=np.all(expanded[2][I]==firsts[c],axis=1)
    rows=json.loads((out/'receipt.json').read_text());expected=set(itertools.product(targets,['plausible1','plausible2'],[8,16,32,48],POLICIES));seen=set()
    summary=defaultdict(lambda:defaultdict(int));queries=work=intersections=0;sample=None
    for row in rows:
        k=tuple(row[n] for n in ['target','regime','budget','policy']);assert k in expected and k not in seen;seen.add(k)
        c,g,b,p=k;truth=truths[c];inside=truth in ss;assert row['inside_small']==inside
        e=recompute(row,truth,small,expanded,orders[c],firsts[c],masks[c],sizes);compare(row,e)
        if sample is None and p=='lazy2-guard' and row['queries'] and row['switch_at'] is not None:sample=(row,e)
        queries+=row['queries'];work+=row['query_evaluations'];intersections+=row['partition_intersections']
        for stratum in ['all','inside-small' if inside else 'outside-small',str(len(c))]:
            a=summary[(p,b,g,stratum)]
            a['n']+=1;a[row['outcome']]+=1;a['query_cost']+=row['query_cost'];a['queries']+=row['queries'];a['query_evaluations']+=row['query_evaluations'];a['partition_intersections']+=row['partition_intersections'];a['switches']+=int(row['switch_at'] is not None);a['initial_errors']+=row['initial_error'];a['paid_errors']+=row['paid_errors'];a['fallbacks']+=row['fallbacks']
    assert seen==expected and sample is not None
    r,e=sample;controls=[]
    for name in ['initial','query','answer','band','switch','cost','selection','outcome']:
        b=copy.deepcopy(r)
        if name=='initial':b['initial_observation'][0]+=1
        elif name=='query':b['trace'][0][0]=(b['trace'][0][0]+1)%125
        elif name=='answer':b['trace'][0][1][0]+=1
        elif name=='band':b['trace'][0][3][0]+=1
        elif name=='switch':b['switch_at']+=1
        elif name=='cost':b['query_cost']+=1
        elif name=='selection':b['selection']='ZZ'
        else:b['outcome']='wrong' if r['outcome']!='wrong' else 'correct'
        try:compare(b,e)
        except AssertionError:controls.append(name)
        else:raise RuntimeError(name+' corruption accepted')
    assert seen-{next(iter(seen))}!=expected;controls.append('missing_row')
    report={'outcomes':len(rows),'queries':queries,'query_evaluations':work,'partition_intersections':intersections,'small_classes':len(small[0]),'expanded_classes':len(expanded[0]),'controls_rejected':controls,'receipt_sha256':hashlib.sha256((out/'receipt.json').read_bytes()).hexdigest(),'elapsed_s':time.perf_counter()-st}
    (out/'audit.json').write_text(json.dumps(report,indent=2)+'\n');(out/'summary.json').write_text(json.dumps({'|'.join(map(str,k)):v for k,v in sorted(summary.items())},indent=2)+'\n');print(report)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);z=p.parse_args();audit(z.out)
