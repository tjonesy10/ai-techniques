"""X80: retrospective contextual bandit estimator diagnostic."""
import base64,gzip,hashlib,json,sys,random,bisect,math
from pathlib import Path
DEV="01692ae173969408a2021ccad37d891e24fe1759a3a43dec899661b41be48f0b"
TEST="de001f90d0b881116e5f6855355a7c2bb471950eb083ff1581427301b6eb7f6f"
REGIMES=("uniform","opposed","zero")
TARGETS=("margin-25","margin-50")
SEEDS=range(310,342)
def read(p,expected):
    raw=gzip.decompress(base64.b64decode(Path(p).read_bytes(),validate=True))
    assert hashlib.sha256(raw).hexdigest()==expected
    return [json.loads(l) for l in raw.splitlines()]
def fit(dev):
    margins=sorted(r[5] for r in dev);cuts=[margins[len(dev)*k//4] for k in (1,2,3)]
    sums=[[1,1] for _ in range(4)];counts=[2]*4
    for _,g,_,c,r,m in dev:
        i=bisect.bisect_right(cuts,m)
        counts[i]+=1;sums[i][0]+=c==g;sums[i][1]+=r==g
    return dict(cuts=cuts,values=[[s/n for s in pair] for pair,n in zip(sums,counts)],counts=counts)
def context_prop(m,med,reg):
    return .5 if reg=="uniform" else (.05 if m<med else .95) if reg=="opposed" else float(m>=med)
def log(test,model,reg,seed):
    rnd=random.Random(seed);output=[]
    for i,g,_,c,r,m,flags in test:
        p=context_prop(m,model["cuts"][1],reg)
        a=int(rnd.random()<p)
        output.append([i,m,int(bool(flags&(1<<3))),int(bool(flags&(1<<5))),a,int((r if a else c)==g),p])
    return output
def digest(ls):
    return hashlib.sha256(json.dumps(ls,separators=(",",":")).encode()).hexdigest()
def estimate(ls,model,j):
    dm=ips=dr=wrongips=wrongdr=weight=weight2=0.;n=len(ls)
    match=unsupported=exact_part=rich=0
    for i,m,t25,t50,a,y,p in ls:
        t=(t25,t50)[j];rich+=t;q=p if t else 1-p
        mu=model["values"][bisect.bisect_right(model["cuts"],m)][t];dm+=mu
        if q==0:unsupported+=1;continue
        if a==t:
            w=1/q;match+=1;weight+=w;weight2+=w*w
            ips+=w*y;dr+=w*(y-mu);wrongips+=2*y;wrongdr+=2*(y-mu);exact_part+=y
    result=dict(dm=dm/n,ips=None,snips=None,dr=None,wrong_ips=None,wrong_dr=None,match=match,unsupported=unsupported,ess=weight*weight/weight2 if weight2 else 0.,rich=rich,bounds=None)
    if unsupported:
        result["bounds"]=[exact_part/n,(exact_part+unsupported)/n] # zero regime deterministic on supported rows
    else:
        result.update(ips=ips/n,snips=ips/weight if weight else None,dr=(dm+dr)/n,wrong_ips=wrongips/n,wrong_dr=(dm+wrongdr)/n)
    return result
def main(argv):
    if argv[0]=="fit":
        model=fit(read(argv[1],DEV))
        Path(argv[2]).write_text(json.dumps(model,sort_keys=True,indent=2)+"\n")
        return
    model=json.loads(Path(argv[1]).read_text());test=read(argv[2],TEST);rows=[]
    for reg in REGIMES:
        for seed in SEEDS:
            ls=log(test,model,reg,seed);dg=digest(ls)
            for j,target in enumerate(TARGETS):
                rows.append(dict(regime=reg,seed=seed,target=target,log_sha=dg,**estimate(ls,model,j)))
    Path(argv[3]).write_text(json.dumps(rows,separators=(",",":"))+"\n")
if __name__=="__main__":main(sys.argv[1:])
