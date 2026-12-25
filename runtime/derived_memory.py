"""Typed derived facts cached against a trusted complete before/after change feed."""
from dataclasses import dataclass
from collections import defaultdict
from hashlib import sha256
import json

def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def digest(x):return sha256(canonical(x).encode()).hexdigest()
@dataclass(frozen=True)
class View:
    group:int|None
    op:str
    def contribution(self,row):
        if row is None or self.group is not None and row[0]!=self.group:return None
        return 1 if self.op=="count" else row[1]

@dataclass
class Entry:
    answer:object
    revision:int
    ids:set

class DerivedMemory:
    def __init__(self,rows,views,policy):
        if policy not in ("always","global","row","scan","indexed"):raise ValueError("policy")
        self.rows=dict(rows);self.views=tuple(views);self.policy=policy
        self.index=defaultdict(list)
        for i,v in enumerate(views):self.index[v.group].append(i)
        self.cache={};self.dirty=set();self.revision=0;self.scans=0;self.checks=0;self.misses=0;self.hits=0
    def apply(self,changes):
        # Check complete batch before mutating state; fixture promises sequential before images.
        staged={}
        for rid,old,new in changes:
            current=staged.get(rid,self.rows.get(rid))
            if current!=old or old==new:raise ValueError("bad change")
            staged[rid]=new
        for rid,old,new in changes:
            if self.policy in ("row","scan","indexed"):
                if self.policy=="indexed":
                    groups={None}
                    for row in (old,new):
                        if row is not None:groups.add(row[0])
                    candidates=sorted(i for g in groups for i in self.index[g])
                else:candidates=range(len(self.views))
                for i in candidates:
                    if i not in self.cache or i in self.dirty:continue
                    self.checks+=1
                    if self.policy=="row":changed=rid in self.cache[i].ids
                    else:changed=self.views[i].contribution(old)!=self.views[i].contribution(new)
                    if changed:self.dirty.add(i)
            if new is None:self.rows.pop(rid)
            else:self.rows[rid]=new
        self.revision+=1
    def read(self,i):
        v=self.views[i];e=self.cache.get(i)
        hit=e is not None and self.policy!="always" and i not in self.dirty and (self.policy!="global" or e.revision==self.revision)
        if hit:self.hits+=1
        else:
            self.misses+=1;self.scans+=len(self.rows)
            selected=[(rid,row[1]) for rid,row in self.rows.items() if v.group is None or row[0]==v.group]
            values=[x[1] for x in selected]
            if v.op=="count":answer=len(values)
            elif v.op=="sum":answer=sum(values) if values else None
            elif v.op=="min":answer=min(values) if values else None
            elif v.op=="max":answer=max(values) if values else None
            elif v.op=="bag":answer=sorted(values)
            else:raise ValueError("op")
            e=Entry(answer,self.revision,{x[0] for x in selected} if self.policy=="row" else set())
            if self.policy!="always":self.cache[i]=e;self.dirty.discard(i)
        return {"view":i,"revision":self.revision,"computed":e.revision,"hit":hit,"answer":digest(e.answer),"scans":self.scans,"checks":self.checks}
    def storage(self):
        return len(canonical({"entries":{i:[e.answer,e.revision,sorted(e.ids)] for i,e in self.cache.items()},"dirty":sorted(self.dirty)}).encode())
