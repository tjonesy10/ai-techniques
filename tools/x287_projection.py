"""Exact finite query projection via pruned DFS and two DP variable orders."""
import argparse,collections,itertools,json,random,time
from pathlib import Path

FAMILIES=('symmetric','sparse','dense','conflict')

def fixture(f,k):
    n=8+k%3;upper=3 if n<10 else 2
    rng=random.Random(28700+100*FAMILIES.index(f)+k)
    w=[rng.randint(0,upper) for _ in range(n)]
    if f=='symmetric':rows=[[1]*n];query=[1]*n if k%2==0 else [int(i<n//2) for i in range(n)]
    elif f=='sparse':rows=[[1,1,1]+[0]*(n-3)];query=[1,0,1]+[0]*(n-3)
    elif f=='dense':rows=[[rng.randint(-3,3) for _ in range(n)] for _ in range(2)];query=[rng.randint(-3,3) for _ in range(n)]
    elif f=='conflict':rows=[[1]*n,[1]*n];query=[1]*n
    else:raise ValueError(f)
    target=[sum(a*b for a,b in zip(row,w)) for row in rows]
    if f=='conflict':target[1]+=1
    return dict(id=f'{f}-{k}',family=f,seed=k,n=n,upper=upper,rows=rows,target=target,query=query)

def suffix(c,order):
    m=len(c['target']);mins=[[0]*m for _ in range(len(order)+1)];maxs=[[0]*m for _ in range(len(order)+1)]
    for i in range(len(order)-1,-1,-1):
        for j,row in enumerate(c['rows']):
            v=row[order[i]]*c['upper'];mins[i][j]=mins[i+1][j]+min(0,v);maxs[i][j]=maxs[i+1][j]+max(0,v)
    return mins,maxs

def outcome(worlds,part,q):
    w=[max((len(v) for v in p.values()),default=0) for p in part]
    return dict(worlds=worlds,query=sorted(q),partitions=[{str(k):sorted(v) for k,v in p.items()} for p in part],worst=w,action='CONFLICT' if not worlds else 'ANSWER' if len(q)==1 else 'ASK_X0' if w[0]<=w[1] else 'ASK_X1')

def add_project(part,q,x,y,v):
    q.add(v);part[0].setdefault(x,set()).add(v);part[1].setdefault(y,set()).add(v)

def dfs(c):
    order=list(range(c['n']));mins,maxs=suffix(c,order);target=c['target'];u=c['upper'];m=len(target)
    cols=[tuple(row[i] for row in c['rows']) for i in order];qcoef=c['query']
    part=[{},{}];qs=set();worlds=attempts=retained=peak=0
    def visit(i,es,q,x,y):
        nonlocal worlds,attempts,retained,peak
        peak=max(peak,i+1)
        if i==c['n']:
            worlds+=1;add_project(part,qs,x,y,q);return
        col=cols[i];lo,hi=mins[i+1],maxs[i+1]
        for v in range(u+1):
            attempts+=1
            new=tuple(es[j]+col[j]*v for j in range(m))
            if any(not lo[j]<=target[j]-new[j]<=hi[j] for j in range(m)):continue
            retained+=1
            visit(i+1,new,q+qcoef[i]*v,v if i==0 else x,v if i==1 else y)
    visit(0,(0,)*m,0,-1,-1)
    return outcome(worlds,part,qs),dict(attempts=attempts,retained=retained,peak_frontier_or_stack=peak,projection_entries=sum(len(x) for p in part for x in p.values())+len(qs))

def dp(c,hidden_first=False):
    order=list(range(2,c['n']))+[0,1] if hidden_first else list(range(c['n']))
    mins,maxs=suffix(c,order);target=c['target'];u=c['upper'];m=len(target);qcoef=c['query']
    states={(0,)*m+(0,-1,-1):1};attempts=retained=0;peak=1
    for i,var in enumerate(order):
        lo,hi=mins[i+1],maxs[i+1];col=tuple(row[var] for row in c['rows']);newstates={}
        for key,count in states.items():
            es=key[:m];q,x,y=key[m:]
            for v in range(u+1):
                attempts+=1;new=tuple(es[j]+col[j]*v for j in range(m))
                if any(not lo[j]<=target[j]-new[j]<=hi[j] for j in range(m)):continue
                retained+=1;z=new+(q+qcoef[var]*v,v if var==0 else x,v if var==1 else y)
                newstates[z]=newstates.get(z,0)+count
        peak=max(peak,len(states)+len(newstates));states=newstates
    part=[{},{}];qs=set();worlds=0
    for key,count in states.items():
        v,x,y=key[m:];worlds+=count;add_project(part,qs,x,y,v)
    return outcome(worlds,part,qs),dict(attempts=attempts,retained=retained,peak_frontier_or_stack=peak,projection_entries=sum(len(x) for p in part for x in p.values())+len(qs))

def run(out):
    rows=[]
    for f in FAMILIES:
        for k in range(6):
            c=fixture(f,k);solvers={}
            for name,method in [('dfs',lambda:dfs(c)),('dp',lambda:dp(c)),('hidden_first',lambda:dp(c,True))]:
                cpu,wall=time.process_time(),time.monotonic();r,m=method();m.update(cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-wall)
                solvers[name]=dict(outcome=r,metrics=m)
            rows.append(dict(case=c,solvers=solvers))
    out.mkdir(parents=True,exist_ok=True);(out/'report.json').write_text(json.dumps(dict(rows=rows),indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.output)
