"""Independent coordinate BFS and path validation, no candidate search imports."""
import collections,copy,hashlib,json,sys,time
from pathlib import Path
def verify(data,root):
    summary=[];rejected=0;first=None
    for record in data:
        for src in record["sources"]:
            assert hashlib.sha256((root/src["member"]).read_bytes()).hexdigest()==src["sha256"]
        name=record["name"]
        raw=(root/(name+".map")).read_text().splitlines()
        lines=raw[4:]; W=len(lines[0]); H=len(lines)
        open_cells={(x,y) for y,row in enumerate(lines) for x,c in enumerate(row) if c in ".G"}
        def bfs(start,goal=None):
            seen={start:0};q=collections.deque([start]);n=0
            while q:
                x,y=q.popleft();n+=1
                if (x,y)==goal:return seen[goal],n
                for a in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                    if a in open_cells and a not in seen:seen[a]=seen[(x,y)]+1;q.append(a)
            if goal is None:return seen,n
            raise AssertionError("disconnected")
        def coord(n):return (n%W,n//W)
        def check(p,s,e,d):
            path=p["path"];assert path[0]==s and path[-1]==e and len(path)==d+1
            assert all(type(n) is int and coord(n) in open_cells for n in path)
            assert len(path)==len(set(path))
            assert all(abs(x-u)+abs(y-v)==1 for (x,y),(u,v) in zip(map(coord,path),map(coord,path[1:])))
            assert type(p["expansions"]) is int and len(path)<=p["expansions"]<=len(open_cells)
        assert len(record["rows"])==128
        source_rows=(root/(name+"-random-1.scen")).read_text().splitlines()[1:129]
        setup=0;tables=[];anchors=[]
        for k in range(4):
            if k==0:a=min(open_cells,key=lambda p:p[1]*W+p[0])
            else:a=max(open_cells-set(anchors),key=lambda p:(min(t.get(p,-1) for t in tables),-(p[1]*W+p[0])))
            assert coord(record["landmarks"][k])==a
            d,n=bfs(a);setup+=n;tables.append(d);anchors.append(a)
        assert setup==record["setup"] and record["distance_entries"]==4*W*H
        totals={"manhattan":0,"landmark":setup};elapsed={"manhattan":0,"landmark":record["setup_seconds"]};prefix={};audit_pops=setup;breakeven=None
        for i,(row,sc) in enumerate(zip(record["rows"],source_rows)):
            _,_,_,_,x,y,u,v,_=sc.split()
            s=int(y)*W+int(x);e=int(v)*W+int(u)
            assert row["i"]==i and row["start"]==s and row["goal"]==e
            d,n=bfs(coord(s),coord(e));audit_pops+=n
            for pol in totals:
                p=row[pol];check(p,s,e,d);totals[pol]+=p["expansions"];elapsed[pol]+=p["seconds"]
            if first is None:
                first=True
                for field,val in (("path",[-1]),("path",[e,s]),("path",row["manhattan"]["path"]+[e]),("expansions",0),("expansions",len(open_cells)+1),("expansions",1.5)):
                    mutant=copy.deepcopy(row["manhattan"]);mutant[field]=val
                    try:check(mutant,s,e,d)
                    except AssertionError:rejected+=1
                    else:raise AssertionError("corrupt control accepted")
            if breakeven is None and totals["landmark"]<=totals["manhattan"]:breakeven=i+1
            if i+1 in (1,8,32,128):prefix[i+1]=dict(totals)
        summary.append(dict(name=name,setup=setup,queries=128,entries=record["distance_entries"],serialized_bytes=record["serialized_bytes"],prefix=prefix,first_breakeven=breakeven,elapsed=elapsed,audit_pops=audit_pops,sources=record["sources"]))
    assert rejected==6
    return dict(maps=summary,verified_paths=512,corruptions_rejected=rejected)
if __name__=="__main__":
    start=time.perf_counter();r=verify(json.load(open(sys.argv[1])),Path(sys.argv[2]));r["audit_seconds"]=time.perf_counter()-start;print(json.dumps(r,indent=2))
