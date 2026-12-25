"""Coordinate BFS reference and independent frozen decision replay."""
import collections,copy,hashlib,json,sys,time
from pathlib import Path
NAMES=("empty-48-48","room-64-64-8","random-64-64-10","maze-128-128-10")
def verify(records,root,mutations=True):
    assert tuple(r["name"] for r in records)==NAMES
    summary=[];validated=0;audit_pops=0
    for rec in records:
        name=rec["name"]
        for src in rec["sources"]:
            assert hashlib.sha256((root/src["member"]).read_bytes()).hexdigest()==src["sha256"]
        lines=(root/(name+".map")).read_text().splitlines()[4:];W=len(lines[0])
        cells={(x,y) for y,row in enumerate(lines) for x,c in enumerate(row) if c in ".G"}
        def coord(n):return n%W,n//W
        def bfs(s,e=None):
            nonlocal audit_pops
            d={s:0};q=collections.deque([s])
            while q:
                x,y=q.popleft();audit_pops+=1
                if (x,y)==e:return d[e]
                for a in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                    if a in cells and a not in d:d[a]=d[(x,y)]+1;q.append(a)
            if e is not None:raise AssertionError("disconnected")
            return d
        pairs=[]
        for row in (root/(name+"-random-1.scen")).read_text().splitlines()[1:129]:
            _,_,_,_,x,y,u,v,_=row.split();s=int(y)*W+int(x);e=int(v)*W+int(u)
            pairs.append((s,e,bfs(coord(s),coord(e))))
        anchors=[];tables=[]
        for k in range(4):
            a=min(cells,key=lambda p:p[1]*W+p[0]) if not k else max(cells-set(anchors),key=lambda p:(min(t.get(p,-1) for t in tables),-(p[1]*W+p[0])))
            anchors.append(a);tables.append(bfs(a))
        setup=sum(len(t) for t in tables);anchor_ids=[y*W+x for x,y in anchors]
        assert len(rec["trials"])==6
        fixed={}
        def checkrow(row,i,s,e,d):
            assert (row["i"],row["start"],row["goal"])==(i,s,e)
            p=row["path"];assert p[0]==s and p[-1]==e and len(p)==d+1
            assert all(type(n) is int and coord(n) in cells for n in p)
            assert all(abs(x-u)+abs(y-v)==1 for (x,y),(u,v) in zip(map(coord,p),map(coord,p[1:])))
            assert type(row["expansions"]) is int and len(p)<=row["expansions"]<=len(cells)
        def checktrial(t):
            h=t["horizon"];pol=t["policy"];assert h in (16,128) and pol in ("never","always","online")
            assert len(t["rows"])==h
            selected=None;excess=0;cost=0
            for i,(row,(s,e,d)) in enumerate(zip(t["rows"],pairs)):
                if (pol=="always" and i==0) or (pol=="online" and selected is None and i in (8,16,32,64) and i<h and (h-i)*excess>=8*i*len(cells)):selected=i
                mode="plain" if selected is None else "memory"
                assert row["mode"]==mode
                checkrow(row,i,s,e,d)
                if selected is None:excess+=row["expansions"]-len(row["path"])
                cost+=row["expansions"]
                if pol=="online":
                    assert (row["path"],row["expansions"])==fixed[(h,"never" if mode=="plain" else "always")][i]
            assert t["invest_at"]==selected
            assert t["setup"]==(0 if selected is None else setup)
            assert t["anchors"]==([] if selected is None else anchor_ids)
            return cost+t["setup"]
        sums=[]
        for t in rec["trials"]:
            h=t["horizon"];p=t["policy"];cost=checktrial(t);validated+=h
            if p!="online":fixed[h,p]=[(r["path"],r["expansions"]) for r in t["rows"]]
            sums.append(dict(horizon=h,policy=p,invest_at=t["invest_at"],setup=t["setup"],total=cost,elapsed=t["elapsed"]))
        for h in (16,128):
            group=[s for s in sums if s["horizon"]==h];assert [s["policy"] for s in group]==["never","always","online"]
            best=min(s["total"] for s in group if s["policy"]!="online")
            for s in group:s["regret_vs_best_fixed"]=s["total"]-best
        summary.append(dict(name=name,cells=len(cells),trials=sums))
        if mutations and name==NAMES[0]:
            t=rec["trials"][2]
            for field,val in (("setup",1),("invest_at",1),("anchors",[0]),("mode","memory"),("expansions",0),("path",[-1])):
                m=copy.deepcopy(t)
                if field in ("mode","expansions","path"):m["rows"][0][field]=val
                else:m[field]=val
                try:checktrial(m)
                except AssertionError:pass
                else:raise AssertionError("corruption accepted "+field)
    assert validated==1728
    return dict(maps=summary,verified_paths=validated,corruptions_rejected=6 if mutations else 0,audit_pops=audit_pops)
if __name__=="__main__":
    start=time.perf_counter();r=verify(json.load(open(sys.argv[1])),Path(sys.argv[2]));r["audit_seconds"]=time.perf_counter()-start;print(json.dumps(r,indent=2))
