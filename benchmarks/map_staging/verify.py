"""Independent coordinate BFS and priority-search reference for every receipt."""
import collections,copy,hashlib,heapq,json,sys,time
from pathlib import Path
NAMES=("empty-32-32","room-64-64-16","random-32-32-20","maze-128-128-2")
POLICIES=("never","one","four","bulk","staged")
def verify(records,root):
    assert tuple(r["name"] for r in records)==NAMES
    summaries=[];checks=0;corruptions=0;bfs_pops=0;astar_pops=0
    for rec in records:
        name=rec["name"]
        for src in rec["sources"]:assert hashlib.sha256((root/src["member"]).read_bytes()).hexdigest()==src["sha256"]
        lines=(root/(name+".map")).read_text().splitlines()[4:];W=len(lines[0]);H=len(lines)
        cells={(x,y) for y,row in enumerate(lines) for x,c in enumerate(row) if c in ".G"}
        C=len(cells)
        adj={p:[a for a in ((p[0]+1,p[1]),(p[0]-1,p[1]),(p[0],p[1]+1),(p[0],p[1]-1)) if a in cells] for p in cells}
        def ix(p):return p[1]*W+p[0]
        def xy(n):return n%W,n//W
        def bfs(start,end=None):
            nonlocal bfs_pops
            d={start:0};q=collections.deque([start])
            while q:
                p=q.popleft();bfs_pops+=1
                if p==end:return d[p]
                for a in adj[p]:
                    if a not in d:d[a]=d[p]+1;q.append(a)
            assert end is None
            return d
        tables=[];anchors=[];setup=[]
        for j in range(4):
            a=min(cells,key=ix) if not j else max(cells-set(anchors),key=lambda p:(min(t.get(p,-1) for t in tables),-ix(p)))
            anchors.append(a);t=bfs(a);tables.append(t);setup.append(len(t))
        def count(s,e,k):
            nonlocal astar_pops
            def h(p):return max([abs(p[0]-e[0])+abs(p[1]-e[1])]+[abs(t[p]-t[e]) for t in tables[:k] if p in t and e in t])
            dist={s:0};q=[(h(s),h(s),ix(s),0,s)];n=0
            while q:
                _,_,_,g,p=heapq.heappop(q)
                if g!=dist[p]:continue
                n+=1;astar_pops+=1
                if p==e:return n
                for a in adj[p]:
                    if g+1<dist.get(a,10**12):
                        dist[a]=g+1;z=h(a);heapq.heappush(q,(g+1+z,z,ix(a),g+1,a))
            raise AssertionError("unreachable")
        pairs=[]
        for line in (root/(name+"-random-1.scen")).read_text().splitlines()[1:129]:
            _,_,_,_,x,y,u,v,_=line.split();s=(int(x),int(y));e=(int(u),int(v))
            pairs.append((s,e,bfs(s,e)))
        cache={}
        def check(row,i,s,e,d,k,buy):
            assert (row["i"],row["start"],row["goal"])==(i,ix(s),ix(e))
            path=row["path"];assert path[0]==ix(s) and path[-1]==ix(e) and len(path)==d+1
            assert all(type(n) is int and xy(n) in cells for n in path)
            assert all(b in adj[a] for a,b in zip(map(xy,path),map(xy,path[1:])))
            assert row["buy"]==buy and row["anchors"]==list(map(ix,anchors[:k+buy])) and row["setup"]==sum(setup[k:k+buy])
            key=(i,k+buy)
            if key not in cache:cache[key]=count(s,e,k+buy)
            assert row["expansions"]==cache[key]
        assert tuple(t["policy"] for t in rec["trials"])==POLICIES
        trials=[]
        for t in rec["trials"]:
            pol=t["policy"];k=0;excess=0;total=0;elapsed=0;prefix={};invest=[];setup_total=0
            assert len(t["rows"])==128
            for i,(row,(s,e,d)) in enumerate(zip(t["rows"],pairs)):
                buy=0
                if i==0 and pol in ("one","four"):buy=1 if pol=="one" else 4
                elif pol=="bulk" and not k and excess>=8*C:buy=4
                elif pol=="staged" and k<4 and excess>=2*C:buy=1
                check(row,i,s,e,d,k,buy);checks+=1
                if checks==1:
                    for field,val in (("path",[-1]),("buy",1),("setup",1),("anchors",[0]),("expansions",0),("start",-1)):
                        m=copy.deepcopy(row);m[field]=val
                        try:check(m,i,s,e,d,k,buy)
                        except AssertionError:corruptions+=1
                        else:raise AssertionError(field)
                if buy:k+=buy;excess=0;invest.append([i,buy])
                excess+=row["expansions"]-len(row["path"])
                setup_total+=row["setup"];total+=row["setup"]+row["expansions"];elapsed+=row["seconds"]
                if i+1 in (8,16,64,128):prefix[i+1]=dict(total=total,setup=setup_total,landmarks=k,elapsed=elapsed)
            trials.append(dict(policy=pol,prefix=prefix,investment=invest,peak_table_bytes=k*W*H*4))
        for h in (8,16,64,128):
            best=min(t["prefix"][h]["total"] for t in trials[:3])
            for t in trials:t["prefix"][h]["regret"]=t["prefix"][h]["total"]-best
        summaries.append(dict(map=name,cells=C,trials=trials))
    assert checks==2560 and corruptions==6
    return dict(maps=summaries,verified_paths=checks,corruptions_rejected=corruptions,reference_bfs_pops=bfs_pops,reference_astar_pops=astar_pops)
if __name__=="__main__":
    start=time.perf_counter();r=verify(json.load(open(sys.argv[1])),Path(sys.argv[2]));r["audit_seconds"]=time.perf_counter()-start;print(json.dumps(r,indent=2))
