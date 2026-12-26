"""Admissible relaxed recipe cost and A* over the frozen X262 joint graph."""
import hashlib, heapq, itertools, json, resource, sys, time
from collections import defaultdict
from pathlib import Path
from tools import x260_tandem_short as b
from tools import x261_tandem_reference as ref
from tools import x262_tandem_search as search

def side(loc):
    # Fixed corridors: appliances/counters at x<2 assistant; x>2 chef.
    return 1 if loc[0]<2 else 0 if loc[0]>2 else None

def lower_bound(s,w,goals):
    """Optimistic per-member mandatory interactions + critical precedence path.

    Each goal assessed separately and then maxed. Ignore unavailable-item
    failures and shared resource competition. A source item already inserted
    somewhere is treated as freely available unless the exact target inserts
    already cover it; this is deliberately optimistic.
    """
    recipe={out:(ins,loc) for ins,loc,out in w.recipes}
    present={}
    for i,a in enumerate(s["agents"]):
        if a[2] is not None:present[a[2]]=("held",i,None,0)
    for loc,item in s["counters"].items():present[item]=("counter",side(loc),loc,0)
    for loc,(ins,out,t) in s["devices"].items():
        for item in ins:present[item]=("inserted",None,None,0)
        if out is not None:present[out]=("product",side(loc),loc,t)
    def goal_bound(kind,loc,item):
        work=[set(),set()]
        placements=[set(),set()]
        def add(actor,operation,name,place=None):
            if actor is not None:
                work[actor].add((operation,name,place))
                if place is not None:placements[actor].add(place)
        def transfer(name,owner,target):
            if owner is not None and target is not None and owner!=target:
                add(owner,"handoff_out",name);add(target,"handoff_in",name)
                return 1  # chef-to-assistant handoff may resolve in one joint step
            return 0
        def ready(name,target=None):
            if name in present:
                typ,owner,where,t=present[name]
                if typ=="inserted":return 0
                if typ=="held":return transfer(name,owner,target)
                if typ=="counter":
                    actor=owner if owner is not None else target
                    add(actor,"counter_pick",name,where)
                    return 1+transfer(name,actor,target)
                if typ=="product":
                    add(owner,"retrieve",name,where)
                    return t+1+transfer(name,owner,target)
            if name in s["raw"]:
                add(1,"raw_pick",name,b.SUPPLY)
                return 1+transfer(name,1,target)
            if name=="empty dish" and s["dish"]:
                add(1,"dish_pick",name,b.DISH)
                return 1+transfer(name,1,target)
            if name in recipe:
                ins,where=recipe[name]
                owner=side(where)
                t=start(name,where)
                add(owner,"retrieve",name,where)
                return t+3+transfer(name,owner,target)
            # Unknown/possibly already consumed: relax to freely available.
            return 0
        def start(name,where):
            if s["devices"][where][1]==name:return 0
            ins,_=recipe[name];owner=side(where)
            already=set(s["devices"][where][0])
            times=[]
            for x in ins:
                if x not in already:
                    times.append(ready(x,owner)+1)
                    add(owner,"insert",x,where)
            add(owner,"start",name,where)
            return max(times,default=0)+1
        if kind=="process" and item in recipe and recipe[item][1]==loc:
            critical=start(item,loc)
        elif kind=="hold":
            critical=ready(item,loc)
        elif kind in ("counter","shared"):
            if kind=="counter" and s["counters"].get(loc)==item:return 0
            if kind=="shared" and any(s["counters"].get(k)==item for k in b.SHARED):return 0
            # Do not presume which agent places; ready(target=None) lower bound.
            critical=ready(item)+1
        elif kind=="deliver":
            if s["delivered"]:return 0
            # Goal delivery may involve plating directly, not pickup. Use 1.
            critical=1
        else:critical=0
        # Only concrete in-corridor targets add movement lower bound.
        agent_bounds=[]
        for i in range(2):
            p,d,*_=s["agents"][i]
            distance=0
            for where in placements[i]:
                candidates=[(x,y,face) for x,y in b.FLOOR if x==p[0] for face,(dx,dy) in b.DIRS.items() if (x+dx,y+dy)==where]
                if len(candidates)!=1:continue
                _,y,face=candidates[0]
                vertical=abs(y-p[1])
                facing=("up" if y<p[1] else "down") if vertical else d
                distance=max(distance,vertical+int(facing!=face))
            agent_bounds.append(len(work[i])+distance)
        return max(critical,*agent_bounds)
    return max((goal_bound(*g) for g in goals),default=0)

def astar(w,g,cap=search.CAP,succ=search.successors,goal_fn=ref.goal,heuristic=lower_bound):
    initial=ref.state_of(w);k=search.key(initial)
    serial=itertools.count()
    first_h=heuristic(initial,w,g)
    heap=[(first_h,first_h,next(serial),0,k,initial)]
    best={k:0};parent={(k,0):(None,None)}
    count={"expanded":0,"joint_checked":0,"legal_joint":0,"reopened":0}
    layers=defaultdict(int);digest=hashlib.sha256();closed=set()
    def result(status,target=None,cost=None):
        witness=[];cur=target
        while cur is not None and parent[cur][0] is not None:
            prev,act=parent[cur];witness.append(act);cur=prev
        return {"status":status,"steps":cost,"witness":list(reversed(witness)),
                "discovered":len(best),**count,"expanded_layers":dict(layers),
                "expansion_digest":digest.hexdigest(),"initial_bound":first_h,
                "frontier_bound":heap[0][0] if heap else None}
    while heap:
        f,h,n,d,k,s=heapq.heappop(heap)
        if best[k]!=d:continue
        if goal_fn(s,g):return result("goal",(k,d),d)
        if count["expanded"]>=cap:
            heapq.heappush(heap,(f,h,n,d,k,s))
            return result("cap")
        if k in closed:count["reopened"]+=1
        closed.add(k);count["expanded"]+=1;layers[d]+=1
        digest.update(repr((d,k)).encode()+b"\n")
        for nxt,acts in succ(s,w,count):
            j=search.key(nxt);nd=d+1
            if nd>=best.get(j,10**9):continue
            best[j]=nd;parent[(j,nd)]=((k,d),acts)
            nh=heuristic(nxt,w,g)
            heapq.heappush(heap,(nd+nh,nh,next(serial),nd,j,nxt))
    return result("exhausted")

def main():
    start=time.process_time();groups=search.selected(sys.argv[1]);results=[];rows=[]
    for k,rs in groups:
        p=rs[0]["prompt"]
        try:res=astar(b.parse_world(p),b.parse_goal(p))
        except (b.Unsupported,IndexError,KeyError,ValueError) as e:res={"status":"unsupported","steps":None,"error":str(e),"witness":[]}
        results.append({"context":k,**res})
        for r in rs:
            out,meta,err=search.plan_outcomes(r["prompt"])
            selected,baseline=search.choice(out,meta,res)
            rows.append({"id":r["id"],"context":k,"outcomes":out,"meta":meta,"choice":selected,"fastest":baseline,"error":err})
    cpu=time.process_time()-start
    raw=json.dumps({"search":results,"rows":rows},sort_keys=True,separators=(",",":")).encode()
    Path(sys.argv[2]).write_bytes(raw)
    print(json.dumps({"contexts":len(results),"presentations":len(rows),"process_cpu_s":cpu,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"receipt_sha256":hashlib.sha256(raw).hexdigest()}))

if __name__=="__main__":main()
