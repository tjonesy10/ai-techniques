import itertools,json,math,sys
from pathlib import Path
from tools.x379_looped_kv import policies,fixture,mat,dot,close

def inputs(seed,T,d):
    xs,w=fixture(seed,T,d)
    _,w2=fixture(seed+100000,T,d)
    return xs,(w,w2)

def execute(xs,ws,slots,reads,depth=None,last_only=False,overwrite=False,hybrid=False):
    d=len(xs[0]); mem={s:[[] for _ in ws] for s in slots}; state=[0.]*d; outputs=[]
    for i,x in enumerate(xs):
        h=[a+.1*b for a,b in zip(x,state)] if hybrid else x[:]; pending={}
        count=depth if depth is not None and (not last_only or i==len(xs)-1) else len(reads)
        for p in range(1,count+1):
            src=reads[min(p,len(reads))-1]; write=[]
            for l,(q,k,v,o) in enumerate(ws):
                pair=(mat(k,h),mat(v,h));query=mat(q,h); past=mem[src][l]+[pair]
                score=[dot(query,k0)/math.sqrt(d) for k0,_ in past]; a=[math.exp(z-max(score)) for z in score]
                context=[sum(w*kv[1][j] for w,kv in zip(a,past))/sum(a) for j in range(d)]
                h=[math.tanh(a+b) for a,b in zip(h,mat(o,context))]
                write.append(pair)
            if p in slots:pending[p]=write
            if overwrite and p>len(reads):pending[slots[-1]]=write
            if hybrid:state=[.7*a+.3*b for a,b in zip(state,h)]
        for s in slots:
            for l,kv in enumerate(pending[s]):mem[s][l].append(kv)
        outputs.append(h)
    vec=[z for s in sorted(mem) for layer in mem[s] for pair in layer for vector in pair for z in vector]
    return dict(vectors=vec,final=outputs[-1],state=state)

def main(config,out):
    c=json.load(open(config)); records=[]
    for seed in c['seeds']:
        xs,ws=inputs(seed,c['tokens'],c['dim']); depths=[]
        for R in c['depths']:
            rows=[]
            for slots,reads in policies(R):
                rows.append(dict(slots=slots,reads=reads,key=(slots,reads[:slots[-1]]),**execute(xs,ws,slots,reads)))
            pairs=bad=naive=miss=0
            for a,b in itertools.combinations(rows,2):
                pairs+=1;equal=close(a['vectors'],b['vectors'],c['tolerance'])
                bad+=a['key']==b['key'] and not equal;miss+=a['key']!=b['key'] and equal;naive+=a['slots']==b['slots'] and not equal
            depths.append(dict(R=R,rows=rows,pairs=pairs,bad=bad,naive=naive,miss=miss,classes=len(set(r['key'] for r in rows))))
        native=tuple(range(1,c['native_depth']+1));branches=[]
        for D in c['extra_depths']:
            arms={}
            for mode in ['ro','overwrite','hybrid']:
                for last in [False,True]:
                    arms[mode+str(int(last))]=execute(xs,ws,native,native,D,last,mode=='overwrite',mode=='hybrid')
            branches.append(dict(D=D,arms=arms))
        records.append(dict(seed=seed,depths=depths,branches=branches))
    Path(out).write_text(json.dumps(records))
if __name__=='__main__':main(*sys.argv[1:])
