"""Exact grid planner using reusable admissible distance tables."""
from collections import deque
from heapq import heappop, heappush
from array import array

class Map:
    def __init__(self, lines):
        self.h=len(lines); self.w=len(lines[0])
        if any(len(r)!=self.w for r in lines):raise ValueError("ragged map")
        self.open={y*self.w+x for y,row in enumerate(lines) for x,c in enumerate(row) if c in ".G"}
        if not self.open:raise ValueError("empty map")
    def neighbors(self,n):
        y,x=divmod(n,self.w)
        for ny,nx in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
            if 0<=ny<self.h and 0<=nx<self.w:
                a=ny*self.w+nx
                if a in self.open:yield a
    def manhattan(self,a,b):
        y,x=divmod(a,self.w);v,u=divmod(b,self.w)
        return abs(y-v)+abs(x-u)
    def bfs(self,start):
        d=array("i",[-1])*(self.w*self.h);d[start]=0
        q=deque([start]); pops=0
        while q:
            n=q.popleft();pops+=1
            for a in self.neighbors(n):
                if d[a]<0:d[a]=d[n]+1;q.append(a)
        return d,pops
    def landmarks(self,k=4):
        nodes=[];tables=[];pops=0
        for _ in range(k):
            if not tables:anchor=min(self.open)
            else:
                anchor=max(self.open-set(nodes),key=lambda n:(min(t[n] for t in tables),-n))
            t,n=self.bfs(anchor);nodes.append(anchor);tables.append(t);pops+=n
        return nodes,tables,pops
    def astar(self,start,goal,tables=()):
        if start not in self.open or goal not in self.open:raise ValueError("endpoint")
        def h(n):
            return max([self.manhattan(n,goal)]+[abs(t[n]-t[goal]) for t in tables if t[n]>=0 and t[goal]>=0])
        best={start:0};parent={start:None};z=h(start);heap=[(z,z,start,0)];pops=0
        while heap:
            _,_,n,g=heappop(heap)
            if best[n]!=g:continue
            pops+=1
            if n==goal:
                p=[]
                while n is not None:p.append(n);n=parent[n]
                return p[::-1],pops
            for a in self.neighbors(n):
                if g+1<best.get(a,10**12):
                    best[a]=g+1;parent[a]=n;z=h(a);heappush(heap,(g+1+z,z,a,g+1))
        raise ValueError("unreachable")
