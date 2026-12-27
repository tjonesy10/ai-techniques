import itertools,json,math,random,sys
from pathlib import Path

def policies(R):
    for j in range(2,R+1):
        for tail in itertools.product((1,j),repeat=R-j+1):
            if j in tail: yield (1,j),(1,)*(j-1)+tail

def fixture(seed,T,d):
    rng=random.Random(seed)
    return [[rng.uniform(-1,1) for _ in range(d)] for _ in range(T)],[[[rng.uniform(-.6,.6) for _ in range(d)] for _ in range(d)] for _ in range(4)]

def mat(m,x):return [sum(a*b for a,b in zip(row,x)) for row in m]
def dot(x,y):return sum(a*b for a,b in zip(x,y))
def execute(tokens,weights,slots,reads,depth=None,last_only=False,overwrite=False):
    cache={s:[] for s in slots}; outputs=[]
    q,k,v,o=weights
    for i,x in enumerate(tokens):
        h=x[:]; current={}
        count=len(reads)
        if depth is not None and (not last_only or i==len(tokens)-1):count=depth
        for p in range(1,count+1):
            s=reads[min(p,len(reads))-1]
            key,val=mat(k,h),mat(v,h)
            query=mat(q,h)
            past=cache[s]+[(key,val)]
            a=[dot(query,k0)/math.sqrt(len(x)) for k0,v0 in past]
            a=[math.exp(z-max(a)) for z in a]
            context=[sum(w*pair[1][j] for w,pair in zip(a,past))/sum(a) for j in range(len(x))]
            h=[math.tanh(a+b) for a,b in zip(h,mat(o,context))]
            if p in slots:current[p]=(key,val)
            if overwrite and p>len(reads):current[slots[-1]]=(key,val)
        for s in slots:cache[s].append(current[s])
        outputs.append(h)
    return cache,outputs
def flat(cache):return tuple(z for k in sorted(cache) for pair in cache[k] for vector in pair for z in vector)
def close(a,b,tol):return len(a)==len(b) and max((abs(x-y) for x,y in zip(a,b)),default=0)<=tol
def main(config,out):
    c=json.load(open(config)); records=[]
    for seed in c['seeds']:
        xs,w=fixture(seed,c['tokens'],c['dim']); depths=[]
        for R in c['depths']:
            rows=[]
            for slots,reads in policies(R):
                cache,output=execute(xs,w,slots,reads)
                rows.append(dict(slots=slots,reads=reads,key=(slots,reads[:slots[-1]]),vectors=flat(cache),final=output[-1]))
            pairs=bad=naive=miss=0
            for a,b in itertools.combinations(rows,2):
                pairs+=1; equal=close(a['vectors'],b['vectors'],c['tolerance'])
                bad+=a['key']==b['key'] and not equal
                miss+=a['key']!=b['key'] and equal
                naive+=a['slots']==b['slots'] and not equal
            depths.append(dict(R=R,rows=rows,pairs=pairs,bad=bad,naive=naive,miss=miss,classes=len(set(r['key'] for r in rows))))
        T=c['native_depth']; native=tuple(range(1,T+1)); branches=[]
        for D in c['extra_depths']:
            arms={}
            for overwrite in [False,True]:
                for last in [False,True]:
                    cache,output=execute(xs,w,native,native,D,last,overwrite)
                    arms[f'{int(overwrite)}{int(last)}']=dict(vectors=flat(cache),final=output[-1])
            branches.append(dict(D=D,arms=arms))
        records.append(dict(seed=seed,depths=depths,branches=branches))
    Path(out).write_text(json.dumps(records))
if __name__=='__main__':main(*sys.argv[1:])
