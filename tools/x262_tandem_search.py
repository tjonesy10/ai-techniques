"""Bounded BFS of free joint actions for short-horizon TandemBench VA."""
import hashlib, json, re, resource, sys, time
from collections import deque, defaultdict
from pathlib import Path
from tools import x260_tandem_short as b
from tools import x261_tandem_empty as c
from tools import x261_tandem_reference as ref

INPUT_SHA="6fc24aa02a6785901570477cee918f489d7884a150cb5ef97c9cd02692185807"
SAMPLE=12
CAP=3000
META="There exists a feasible team plan that is faster than each of the other three candidate plans."

def clone(s):
    return {"agents":[x.copy() for x in s["agents"]],"devices":dict(s["devices"]),
            "counters":dict(s["counters"]),"raw":set(s["raw"]),"dish":s["dish"],"delivered":s["delivered"]}

def key(s):
    return (tuple(tuple(x[:3]) for x in s["agents"]),
            tuple(sorted((k,tuple(sorted(v[0])),v[1],v[2]) for k,v in s["devices"].items())),
            tuple(sorted(s["counters"].items())),tuple(sorted(s["raw"])),s["dish"],s["delivered"])

def actions(s,i,w):
    p,d,*_=s["agents"][i];loc=b.front(p,d)
    a=[("wait",None,None)]+[("move",k,None) for k in b.DIRS]
    if loc in w.counters_allowed:a.extend((k,loc,None) for k in ("pickup","put"))
    elif loc in s["devices"]:a.extend((k,loc,None) for k in ("pickup","put","start","plate"))
    elif loc==b.DISH:a.append(("pickup",loc,None))
    elif loc==b.SUPPLY:a.extend(("retrieve",loc,x) for x in sorted(s["raw"]))
    elif loc==b.DELIVERY:a.append(("deliver",loc,None))
    return a

def advance_movement(s,i,act):
    if act[0]=="move":
        p,d,*_=s["agents"][i]
        p,d=b.move(p,act[1])
        s["agents"][i][0:2]=[p,d]

def finish(s,acts):
    for i,a in enumerate(acts):advance_movement(s,i,a)
    for loc,(ins,out,left) in tuple(s["devices"].items()):
        s["devices"][loc]=(ins,out,max(0,left-1))

def successors(s,w,counters):
    a1=actions(s,1,w)
    pre1={a:ref.effect(s,1,a,w) for a in a1}
    for x in actions(s,0,w):
        eff=ref.effect(s,0,x,w)
        if eff is None:continue
        first=clone(s);ref.apply(first,eff)
        for y in a1:
            counters["joint_checked"]+=1
            exception=y[0] in ("pickup","put") and y[1] in w.counters_allowed
            prior=pre1[y]
            if prior is None and not exception:continue
            post=ref.effect(first,1,y,w)
            if post is None and not (prior is not None and exception):continue
            nxt=clone(first)
            if post is not None:ref.apply(nxt,post)
            finish(nxt,(x,y))
            counters["legal_joint"]+=1
            yield nxt,(x,y)

def bfs(w,goal,cap=CAP,succ=successors,goal_fn=ref.goal):
    """Queue order exact BFS; first new goal is shortest in enumerated graph."""
    initial=ref.state_of(w);k=key(initial)
    parent={k:(None,None)};depth={k:0};q=deque([(k,initial)])
    count={"expanded":0,"joint_checked":0,"legal_joint":0};layers=defaultdict(int)
    digest=hashlib.sha256()
    def result(status,target=None):
        witness=[];cur=target
        while cur is not None and parent[cur][0] is not None:
            prev,act=parent[cur];witness.append(act);cur=prev
        return {"status":status,"steps":depth[target] if target is not None else None,"witness":list(reversed(witness)),
                "discovered":len(parent),**count,"expanded_layers":dict(layers),
                "expansion_digest":digest.hexdigest(),"frontier_depth":depth[q[0][0]] if q else None}
    if goal_fn(initial,goal):return result("goal",k)
    while q and count["expanded"]<cap:
        k,s=q.popleft();d=depth[k]
        layers[d]+=1;count["expanded"]+=1;digest.update(repr(k).encode()+b"\n")
        for nxt,act in succ(s,w,count):
            j=key(nxt)
            if j in parent:continue
            parent[j]=(k,act);depth[j]=d+1
            if goal_fn(nxt,goal):return result("goal",j)
            q.append((j,nxt))
    return result("cap" if q else "exhausted")

def parse_options(p):
    opts=re.split(r"(?m)^([A-D])\.\s*\n",p.split("[Options]",1)[1].strip())
    if len(opts)!=9:raise b.Unsupported("VA option blocks")
    out={};meta=None
    for i in range(1,len(opts),2):
        letter=opts[i];s=opts[i+1].strip()
        if s==META:meta=letter;continue
        m=re.fullmatch(r"Chef: (.+)\nAssistant: (.+)",s)
        if not m:raise b.Unsupported("VA programs")
        pattern=r"Wait until the ([^;\n]+? "+b.COORD+r") is empty"
        def parse(t):
            return b.parse_program(re.sub(pattern,lambda x:"Wait until the "+c.EMPTY_TOKEN+" is present at the "+x[1],t))
        out[letter]=(parse(m[1]),parse(m[2]))
    if meta is None or len(out)!=3:raise b.Unsupported("meta or concrete census")
    return out,meta

def plan_outcomes(p,sim=c.simulate):
    try:
        g=b.parse_goal(p);opts,meta=parse_options(p)
        return {k:sim(p,pr,g) for k,pr in opts.items()},meta,None
    except (b.Unsupported,IndexError,KeyError,ValueError) as e:return None,None,str(e)

def choice(out,meta,res):
    if out is None:return None,None
    finite=sorted((v[0],k) for k,v in out.items() if v[1]=="reached")
    # Baseline fastest candidate, choose first lexical tie, meta if none.
    baseline=finite[0][1] if finite else meta
    if res["status"]!="goal" or any(v[1]=="cap" for v in out.values()):return None,baseline
    opt=res["steps"]
    if not finite or opt<finite[0][0]:return meta,baseline
    best=[k for t,k in finite if t==opt]
    if len(best)==1 and finite[0][0]==opt:return best[0],baseline
    return None,baseline

def selected(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=INPUT_SHA:raise ValueError("input digest")
    groups=defaultdict(list)
    for l in raw.splitlines():
        r=json.loads(l)
        if b.SHORT in r["prompt"]:
            k=hashlib.sha256(r["prompt"].split("[Options]",1)[0].encode()).hexdigest()
            groups[k].append(r)
    if len(groups)!=200 or any(len(v)!=8 for v in groups.values()):raise ValueError("context census")
    return [(k,sorted(groups[k],key=lambda x:x["id"])) for k in sorted(groups)[:SAMPLE]]

def main():
    start=time.process_time();groups=selected(sys.argv[1]);results=[];rows=[]
    for k,rs in groups:
        p=rs[0]["prompt"]
        try:res=bfs(b.parse_world(p),b.parse_goal(p))
        except (b.Unsupported,IndexError,KeyError,ValueError) as e:
            res={"status":"unsupported","steps":None,"error":str(e),"witness":[]}
        results.append({"context":k,**res})
        for r in rs:
            out,meta,err=plan_outcomes(r["prompt"])
            selected_letter,baseline=choice(out,meta,res)
            rows.append({"id":r["id"],"context":k,"outcomes":out,"meta":meta,"choice":selected_letter,"fastest":baseline,"error":err})
    cpu=time.process_time()-start
    raw=json.dumps({"search":results,"rows":rows},sort_keys=True,separators=(",",":")).encode()
    Path(sys.argv[2]).write_bytes(raw)
    print(json.dumps({"contexts":len(results),"presentations":len(rows),"process_cpu_s":cpu,
                      "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"receipt_sha256":hashlib.sha256(raw).hexdigest()}))

if __name__=="__main__":main()
