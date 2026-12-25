"""Horizon-free investments in incrementally constructed exact map memory."""
from runtime.map_memory import Map

POLICIES=("never","one","four","bulk","staged")
class Planner:
    def __init__(self,lines,policy):
        if policy not in POLICIES:raise ValueError("policy")
        self.map=Map(lines);self.policy=policy;self.tables=[];self.nodes=[];self.excess=0;self.done=0
    def build(self,n):
        cost=0
        for _ in range(n):
            if not self.nodes:a=min(self.map.open)
            else:a=max(self.map.open-set(self.nodes),key=lambda x:(min(t[x] for t in self.tables),-x))
            t,used=self.map.bfs(a);self.nodes.append(a);self.tables.append(t);cost+=used
        self.excess=0
        return cost
    def solve(self,s,e):
        k=len(self.tables);p=self.policy;c=len(self.map.open)
        buy=0
        if self.done==0 and p in ("one","four"):buy=1 if p=="one" else 4
        elif p=="bulk" and k==0 and self.excess>=8*c:buy=4
        elif p=="staged" and k<4 and self.excess>=2*c:buy=1
        setup=self.build(buy) if buy else 0
        path,n=self.map.astar(s,e,self.tables)
        self.excess+=n-len(path)
        self.done+=1
        return dict(path=path,expansions=n,setup=setup,buy=buy,anchors=list(self.nodes))
