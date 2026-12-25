"""Independent forward evaluation and scalar backward selection audit."""
import copy,json,sys
import numpy as np
S,A,H=12,3,8
SOURCE=np.array([[1,0,0,-.15],[0,1,0,-.15],[0,0,1,-.15],[1,1,1,-1.]])
GOAL=np.array([[1,.7,0,-.15],[0,1,.7,-.15],[.7,0,1,-.15],[1,-.5,.5,-.3],[-.5,1,.5,-.3],[.5,-.5,1,-.3],[1,1,0,-.8],[0,1,1,-.8]])

def reconstruct(seed):
    rng=np.random.default_rng(seed);p=np.zeros((S,A,S))
    for s in range(S):
        for a in range(A):
            pair=rng.choice(S,2,replace=False)
            for n,prob in zip(pair,(.7,.3)):p[s,a,n]=prob
    rng=np.random.default_rng(seed+10000);c=np.zeros_like(p,dtype=int)
    for s in range(S):
        for a in range(A):
            for n in rng.choice(S,32,p=p[s,a]):c[s,a,n]+=1
    d=p.copy()
    for s in range(0,S,2):d[s,[0,2]]=p[s,[2,0]]
    return p,c,d

def scalar_q(p,w,pol=None):
    values=[0.]*S;q=np.zeros((H,S,A))
    for t in range(H-1,-1,-1):
        for s in range(S):
            for a in range(A):
                q[t,s,a]=sum(float(p[s,a,n])*(w[n%3]+w[3]*a/2+.9*values[n]) for n in range(S) if p[s,a,n])
        values=[max(q[t,s]) if pol is None else q[t,s,pol[t,s]] for s in range(S)]
    return q

def forward(p,w,policy,start):
    dist=np.eye(S)[start];ret=0.
    for t in range(H):
        nxt=np.zeros(S)
        for s in range(S):
            actions=range(A) if policy is None else [policy[t,s]]
            for a in actions:
                mass=dist[s]/len(actions)
                moved=mass*p[s,a]
                ret+=.9**t*sum(moved[n]*(w[n%3]+w[3]*a/2) for n in range(S))
                nxt+=moved
        assert abs(nxt.sum()-1)<1e-10
        dist=nxt
    return ret

def greedy(q,pol):
    assert pol.shape==(H,S) and np.all((0<=pol)&(pol<A))
    assert np.max(q.max(2)-np.take_along_axis(q,pol[:,:,None],2)[:,:,0])<1e-10

def check(data):
    assert data["transitions"]==9216
    assert [(r["seed"],r["goal"]) for r in data["rows"]]==[(s,g) for s in range(950,958) for g in range(8)]
    checks=0
    for row in data["rows"]:
        seed,g=row["seed"],row["goal"];w=GOAL[g]
        assert np.array_equal(row["weights"],w)
        p,c,d=reconstruct(seed);assert np.array_equal(c,row["counts"]);e=c/32
        source=np.array(row["source"])
        for k in range(4):greedy(scalar_q(e,SOURCE[k]),source[k])
        q=np.array([scalar_q(e,w,pol) for pol in source])
        pol={k:np.array(v) for k,v in row["policies"].items()}
        assert set(pol)=={"nearest","best","gpi","planner","stable_oracle","drift_oracle"}
        greedy(q.max(0),pol["gpi"]);greedy(scalar_q(e,w),pol["planner"])
        greedy(scalar_q(p,w),pol["stable_oracle"]);greedy(scalar_q(d,w),pol["drift_oracle"])
        assert np.array_equal(pol["nearest"],source[np.linalg.norm(SOURCE-w,axis=1).argmin()])
        for s in range(S):
            which=[i for i in range(4) if np.array_equal(pol["best"][s],source[i])]
            vals=[q[i,0,s,source[i,0,s]] for i in range(4)]
            assert which and max(vals)-max(vals[i] for i in which)<1e-10
        for kind,m in [("stable",p),("drift",d)]:
            for name,score in row["scores"][kind].items():
                pp=pol.get(name)
                for s in range(S):
                    chosen=pp[s] if name=="best" else pp
                    result=forward(m,w,chosen,s)
                    assert abs(result-score[s])<1e-9
                    checks+=1
        assert set(row["scores"]["stable"])==set(pol)|{"random"}==set(row["scores"]["drift"])
    return checks

def audit(data):
    checks=check(data);reject=[]
    for name in ("policy","value","model","missing","objective"):
        x=copy.deepcopy(data);r=x["rows"][0]
        if name=="policy":r["policies"]["gpi"][0][0]=3
        elif name=="value":r["scores"]["stable"]["gpi"][0]+=1
        elif name=="model":r["counts"][0][0][0]+=1
        elif name=="missing":x["rows"].pop()
        elif name=="objective":r["weights"][0]+=1
        try:check(x)
        except (AssertionError,IndexError,ValueError):reject.append(name)
        else:raise AssertionError(name)
    return dict(checks=checks,rejected=reject)

if __name__=="__main__":print(json.dumps(audit(json.load(open(sys.argv[1])))))
