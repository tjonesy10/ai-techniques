"""Freeze actual ledger expressions and hard negatives; compare typed vs numeric-only."""
import argparse,copy,gzip,hashlib,json,pathlib,resource,time
from tools.claim_expression import load_points,digest,scope,calculate,compile_claim,numeric_only,canonical
def rank(tag,x):return hashlib.sha256((tag+':'+x).encode()).hexdigest()
def expression(op,axis,a,b=None):
    v,u=calculate(op,axis,a,b)
    return dict(op=op,axis=axis,a=a['id'],b=b['id'] if b else None,a_digest=digest(a),b_digest=digest(b) if b else None,scope_digest=digest(scope(a)),unit=u,expected=v)
def make(points):
    rows=list(points.values());pairs=[(a,b) for a in rows for b in rows if a['id']!=b['id'] and scope(a)==scope(b)]
    positives=[]
    for axis in ('quality','cost'):
        for a in sorted(rows,key=lambda a:rank('value:'+axis,a['id']))[:8]:positives.append(expression('value',axis,a))
        for a,b in sorted(pairs,key=lambda p:rank('delta:'+axis,p[0]['id']+'|'+p[1]['id']))[:8]:positives.append(expression('delta',axis,a,b))
    for a,b in sorted([p for p in pairs if p[1]['cost_value']>0],key=lambda p:rank('percent',p[0]['id']+'|'+p[1]['id']))[:16]:positives.append(expression('percent_cost_change','cost',a,b))
    for a,b in sorted(pairs,key=lambda p:rank('dominance',p[0]['id']+'|'+p[1]['id']))[:16]:positives.append(expression('dominates','both',a,b))
    out=[]
    for i,c in enumerate(positives):
        key=f'c{i:02d}';a=points[c['a']]
        other=next(x for x in sorted(rows,key=lambda x:rank(key,x['id'])) if scope(x)!=scope(a))
        out.append(dict(id=key+'-valid',kind='valid',expected_valid=True,claim=c))
        for k in ('value','unit','source','scope','missing'):
            x=copy.deepcopy(c)
            if k=='value':
                if isinstance(c['expected'],bool):x['expected']=not c['expected']
                else:
                    axis=c['axis'] if c['axis'] in ('quality','cost') else 'cost'
                    y=other[axis+'_value'];x['expected']=y if abs(y-c['expected'])>1e-8*max(1,abs(c['expected'])) else c['expected']+.001
            elif k=='unit':x['unit']='seconds' if c['unit']!='seconds' else 'bytes'
            elif k=='source':x['a_digest']=digest(other)
            elif k=='scope':x['scope_digest']=digest(scope(other))
            else:x['a']='UNKNOWN-'+key
            out.append(dict(id=key+'-'+k,kind=k,expected_valid=False,claim=x))
        if c['b'] is not None:
            alt=next(x for x in sorted(rows,key=lambda x:rank(key+'-cross',x['id'])) if scope(x)!=scope(a) and (c['op']!='percent_cost_change' or x['cost_value']>0))
            x=copy.deepcopy(c);x['b']=alt['id'];x['b_digest']=digest(alt);x['expected']=calculate(c['op'],c['axis'],a,alt)[0]
            out.append(dict(id=key+'-cross',kind='cross',expected_valid=False,claim=x))
    zeros=sorted([p for p in pairs if p[1]['cost_value']==0],key=lambda p:rank('zero',p[0]['id']+'|'+p[1]['id']))[:8]
    for j,(a,b) in enumerate(zeros):
        c=expression('delta','cost',a,b);c.update(op='percent_cost_change',unit='percent',expected=0)
        out.append(dict(id=f'zero-{j}',kind='zero_denominator',expected_valid=False,claim=c))
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('plan',type=pathlib.Path);p.add_argument('out',type=pathlib.Path,nargs='?');p.add_argument('--make-plan',action='store_true');a=p.parse_args()
    points=load_points(a.source)
    if a.make_plan:a.plan.write_text(json.dumps(make(points),indent=2)+'\n');return
    cases=json.loads(a.plan.read_text());results=[];t=time.perf_counter();times={'numeric':0.,'compiler':0.}
    for c in cases:
        start=time.perf_counter();naive=numeric_only(c['claim'],points);times['numeric']+=time.perf_counter()-start
        start=time.perf_counter();r=compile_claim(c['claim'],points);times['compiler']+=time.perf_counter()-start
        results.append(dict(id=c['id'],numeric=naive,compiled=r))
    a.out.write_bytes(gzip.compress(canonical(results).encode(),mtime=0))
    print(json.dumps(dict(seconds=times,wall_s=time.perf_counter()-t,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
if __name__=='__main__':main()
