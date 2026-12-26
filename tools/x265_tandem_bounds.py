"""Decision certificates from capped A*; no candidate plan shared between presentations."""
import hashlib, heapq, itertools, json, resource, sys, time
from collections import Counter, defaultdict
from pathlib import Path
from tools import x260_tandem_short as b
from tools import x261_tandem_reference as ref
from tools import x262_tandem_search as search
from tools import x262_tandem_audit as audit
from tools import x263_tandem_astar as prior

def selected(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=search.INPUT_SHA:raise ValueError("input digest")
    groups=defaultdict(list)
    for line in raw.splitlines():
        r=json.loads(line)
        if b.SHORT in r["prompt"]:
            k=hashlib.sha256(r["prompt"].split("[Options]",1)[0].encode()).hexdigest()
            groups[k].append(r)
    if len(groups)!=200 or any(len(v)!=8 for v in groups.values()):raise ValueError("context census")
    return [(k,sorted(groups[k],key=lambda r:r["id"])) for k in sorted(groups)[24:72]]

def bounded(w,g,cap=search.CAP,succ=search.successors,goal_fn=ref.goal):
    # Same order and cap as X263; additionally retain any generated goal.
    initial=ref.state_of(w);k=search.key(initial);serial=itertools.count()
    h=prior.lower_bound(initial,w,g)
    heap=[(h,h,next(serial),0,k,initial)]
    best={k:0};parent={(k,0):(None,None)}
    count=dict(expanded=0,joint_checked=0,legal_joint=0,reopened=0)
    layers=defaultdict(int);digest=hashlib.sha256();closed=set()
    upper=None;upper_key=None
    if goal_fn(initial,g):upper=0;upper_key=(k,0)
    def path(cur):
        witness=[]
        while cur is not None and parent[cur][0] is not None:
            prev,act=parent[cur];witness.append(act);cur=prev
        return list(reversed(witness))
    def result(status,frontier=None,target=None,cost=None):
        return {"status":status,"steps":cost,"witness":path(target),
                "discovered":len(best),**count,"expanded_layers":dict(layers),
                "expansion_digest":digest.hexdigest(),"initial_bound":h,
                "frontier_bound":frontier,
                "upper_steps":upper,"upper_witness":path(upper_key)}
    while heap:
        f,nh,n,d,k,s=heapq.heappop(heap)
        if best[k]!=d:continue
        if goal_fn(s,g):
            # Prior's printed frontier may contain stale entries; the popped
            # goal and its own g are what constitute the optimality certificate.
            return result("goal",heap[0][0] if heap else None,(k,d),d)
        if count["expanded"]>=cap:return result("cap",f)
        if k in closed:count["reopened"]+=1
        closed.add(k);count["expanded"]+=1;layers[d]+=1
        digest.update(repr((d,k)).encode()+b"\n")
        for nxt,acts in succ(s,w,count):
            j=search.key(nxt);nd=d+1
            if nd>=best.get(j,10**9):continue
            best[j]=nd;parent[(j,nd)]=((k,d),acts)
            if goal_fn(nxt,g) and (upper is None or nd<upper):
                upper=nd;upper_key=(j,nd)
            est=prior.lower_bound(nxt,w,g)
            heapq.heappush(heap,(nd+est,est,next(serial),nd,j,nxt))
    return result("exhausted")

def certify(out,meta,res):
    old,fast=search.choice(out,meta,res)
    if old is not None:return old,"exact",fast
    if not out or res["status"]!="cap" or any(v[1]=="cap" for v in out.values()):
        return None,"unresolved",fast
    finite=sorted((v[0],k) for k,v in out.items() if v[1]=="reached")
    upper=res["upper_steps"];lower=res["frontier_bound"]
    # A shorter explicit free plan disproves ALL concrete choices, even if
    # optimality is unknown. No upper bound borrowed from other presentations.
    if upper is not None and (not finite or upper<finite[0][0]):
        return meta,"shorter_witness",fast
    # Equality with a unique simulated concrete path pins the optimum
    # conditional on admissibility and completeness. A strict > is a
    # contradiction with the concrete upper bound, not a proof.
    if finite and lower==finite[0][0] and (len(finite)==1 or finite[1][0]>lower):
        return finite[0][1],"matching_bound",fast
    return None,"unresolved",fast

def run(inp,mode,succ=search.successors,goal_fn=ref.goal,sim=search.c.simulate):
    rows=[];results=[]
    for k,rs in selected(inp):
        p=rs[0]["prompt"]
        try:
            w=b.parse_world(p);g=b.parse_goal(p)
            if mode=="baseline":res=prior.astar(w,g,succ=succ,goal_fn=goal_fn)
            else:res=bounded(w,g,succ=succ,goal_fn=goal_fn)
        except (b.Unsupported,IndexError,KeyError,ValueError) as e:
            res={"status":"unsupported","steps":None,"error":str(e),"witness":[]}
        results.append({"context":k,**res})
        for r in rs:
            out,meta,err=search.plan_outcomes(r["prompt"],sim=sim)
            if mode=="baseline":
                choice,fast=search.choice(out,meta,res);reason="exact" if choice is not None else "unresolved"
            else:choice,reason,fast=certify(out,meta,res)
            rows.append(dict(id=r["id"],context=k,outcomes=out,meta=meta,choice=choice,reason=reason,fastest=fast,error=err))
    return {"search":results,"rows":rows}

def normalize(obj):return json.loads(json.dumps(obj))
def check(inp,keysfile,basefile,candfile):
    start=time.process_time()
    raw=Path(keysfile).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=audit.KEY_SHA:raise ValueError("key digest")
    keys={r["id"]:r for r in map(json.loads,raw.splitlines())}
    base=json.loads(Path(basefile).read_bytes());cand=json.loads(Path(candfile).read_bytes())
    alternate=normalize(run(inp,"bounded",succ=audit.successors,goal_fn=audit.goal_fn,sim=ref.simulate))
    if cand!=alternate:raise ValueError("independent physical receipt mismatch")
    base_s={r["context"]:r for r in base["search"]}
    cand_r={r["id"]:r for r in cand["rows"]};base_r={r["id"]:r for r in base["rows"]}
    if len(base_s)!=48 or len(cand_r)!=384 or set(cand_r)!=set(base_r):raise ValueError("census")
    witnesses=0
    for r in cand["search"]:
        orig=base_s[r["context"]]
        if {k:v for k,v in r.items() if k not in ("upper_steps","upper_witness")}!=orig:raise ValueError("search changed")
    for ctx,rs in selected(inp):
        p=rs[0]["prompt"];res=next(r for r in cand["search"] if r["context"]==ctx)
        if res.get("upper_steps") is not None:
            if len(res["upper_witness"])!=res["upper_steps"] or not audit.replay(b.parse_world(p),b.parse_goal(p),res["upper_witness"]):raise ValueError("invalid witness")
            witnesses+=1
    counts=Counter();pairs=defaultdict(list);reasons=Counter()
    for key,row in cand_r.items():
        old=base_r[key];source=keys[key]
        if row["outcomes"]!=old["outcomes"] or row["meta"]!=old["meta"]:raise ValueError("plan discrepancy")
        if source["condition"] not in ("removed","retained"):raise ValueError("condition")
        removed=source["condition"]=="removed"
        correct=row["choice"] is not None and ((row["choice"]==row["meta"])==removed)
        base_correct=old["choice"] is not None and ((old["choice"]==row["meta"])==removed)
        counts.update(n=1,answered=int(row["choice"] is not None),correct=int(correct),baseline_answered=int(old["choice"] is not None),baseline_correct=int(base_correct),prior_correct_retained=int(correct and base_correct),false_meta=int(row["choice"]==row["meta"] and not removed),baseline_false_meta=int(old["choice"]==row["meta"] and not removed))
        if row["reason"]!="exact" and row["choice"] is not None and not correct:counts["new_wrong"]+=1
        reasons[row["reason"]]+=1
        pairs[row["context"]].append((source["condition"],source["rotation"],correct,base_correct))
    for rs in pairs.values():
        if {(r[0],r[1]) for r in rs}!={(s,i) for s in ("retained","removed") for i in range(4)}:raise ValueError("pair census")
        counts["all8"]+=all(r[2] for r in rs);counts["baseline_all8"]+=all(r[3] for r in rs)
    print(json.dumps(dict(counts=counts,reasons=reasons,upper_witnesses=witnesses,independent_receipts_equal=True,audit_cpu_s=time.process_time()-start,audit_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),sort_keys=True))

def main():
    mode=sys.argv[1]
    if mode=="audit":return check(*sys.argv[2:])
    start=time.process_time();obj=run(sys.argv[2],mode);raw=json.dumps(obj,sort_keys=True,separators=(",",":")).encode()
    Path(sys.argv[3]).write_bytes(raw)
    print(json.dumps(dict(process_cpu_s=time.process_time()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipt_sha256=hashlib.sha256(raw).hexdigest())))
if __name__=="__main__":main()
