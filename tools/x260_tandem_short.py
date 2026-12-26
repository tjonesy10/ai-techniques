"""Small finite text-world interpreter for TandemBench short-horizon DA only."""
from collections import deque
from dataclasses import dataclass, field
from functools import lru_cache
import hashlib
import json
import re
import resource
import sys
import time
from pathlib import Path

INPUT_SHA = "532c292f6c953faaa9b613d374afcdc4da78ed472e50efa8e99aeb1edeaa153e"
DIRS = {"up":(0,-1), "down":(0,1), "left":(-1,0), "right":(1,0)}
APPS = {"pot":(3,0),"oven":(4,3),"chopping board":(0,2),"blender":(1,4)}
SHARED = {(2,1),(2,2),(2,3)}
PRIVATE = {(1,0),(4,1),(4,2)}
SUPPLY=(0,1); DISH=(0,3); DELIVERY=(3,4)
FLOOR={(x,y) for x in (1,3) for y in (1,2,3)}
COORD=r"\((\d+),\s*(\d+)\)"
SHORT="A member who finishes the listed steps first waits. If both finish but the goal is still unmet"
LETTERS="ABCD"


class Unsupported(ValueError): pass
class Invalid(ValueError): pass


def coord(s):
    m=re.search(COORD,s)
    if not m: raise Unsupported(s)
    return tuple(map(int,m.groups()))


def section(p,a,b):
    return p.split("["+a+"]",1)[1].split("["+b+"]",1)[0].strip()


def front(p,d):
    a,b=DIRS[d]
    return p[0]+a,p[1]+b


def move(p,d):
    q=front(p,d)
    return (q if q in FLOOR else p,d)


@lru_cache(None)
def navigation(p,d,target):
    """First action of shortest pose path; None means already facing."""
    queue=deque([(p,d,None)])
    seen={(p,d)}
    while queue:
        a,b,initial=queue.popleft()
        if front(a,b)==target:
            return initial
        for direct in DIRS:
            n=move(a,direct)
            if n not in seen:
                seen.add(n);queue.append((*n,initial or direct))
    raise Invalid("unreachable target")


def direct_navigation(p,d,target):
    """Independent closed-form first move for single-column map."""
    poses=[(x,y,k) for x,y in FLOOR if x==p[0] for k,(dx,dy) in DIRS.items() if (x+dx,y+dy)==target]
    if len(poses)!=1: raise Invalid("unreachable/nonunique target pose")
    _,y,k=poses[0]
    if p[1]!=y:return "down" if p[1]<y else "up"
    return None if d==k else k


@dataclass
class Member:
    p:tuple
    d:str
    hold:str|None=None
    i:int=0


@dataclass
class Appliance:
    items:list=field(default_factory=list)
    product:str|None=None
    left:int=0


@dataclass
class World:
    members:list
    apps:dict
    counters:dict
    recipes:list
    available:set
    dish_available:bool
    counters_allowed:set
    final:str
    plating:bool
    delivered:bool=False

    def ancestry(self,item):
        matches=[ins for ins,app,out in self.recipes if out==item]
        if not matches:return {item}
        return set().union(*(self.ancestry(x) for x in matches[0]))


def parse_recipe(p):
    m=re.search(r"^Recipe: (.+)$",p,re.M)
    if not m:raise Unsupported("recipe")
    sections=m[1].split("; ")
    recipes=[]
    for r in sections[:-1]:
        m=re.fullmatch(r"(.+) --\w+ at the (chopping board|oven|pot|blender)--> (.+)",r)
        if not m:raise Unsupported(r)
        recipes.append((tuple(m[1].split(", ")),APPS[m[2]],m[3]))
    if sections[-1] not in ("plate the finished food in a dish, then deliver it.","deliver the finished food directly."):raise Unsupported(sections[-1])
    return recipes,sections[-1].startswith("plate")


def parse_world(p):
    recipes,plating=parse_recipe(p)
    counters_allowed=SHARED if "items may be placed or retrieved only at shared counters" in p else SHARED|PRIVATE
    if not ("items may be placed or retrieved only at shared counters" in p or "items may be placed or retrieved at all 6 reachable counters" in p):raise Unsupported("map permissions")
    block=section(p,"Current Global State","Question")
    members=[];apps={x:Appliance() for x in APPS.values()};counters={}
    dish=False
    for line in block.splitlines():
        if line.startswith(("Chef:","Assistant:")):
            m=re.fullmatch(r"(Chef|Assistant): position "+COORD+r", facing (up|down|left|right), holding: (.+)\.",line)
            if not m or m[1] != ("Chef" if not members else "Assistant"):raise Unsupported(line)
            members.append(Member((int(m[2]),int(m[3])),m[4],None if m[5]=="none" else m[5]))
        elif line.startswith("The empty dish has not yet been collected"):dish=True
        elif line.startswith(("Start timing","Apart from")):continue
        elif "Contains " in line:
            counters[coord(line)]=line.split("Contains ",1)[1].removesuffix(".")
        elif "Inserted: " in line:
            apps[coord(line)].items=line.split("Inserted: ",1)[1].split(". Processing has not started.")[0].split(", ")
        elif "finished processing and have not been retrieved." in line or "finished processing and has not been retrieved." in line:
            v=line.split(": ",1)[1]
            m=re.fullmatch(r"(.+) (?:have|has) finished processing and (?:have|has) not been retrieved\.",v)
            if not m:raise Unsupported(line)
            apps[coord(line)]=Appliance([],m[1],0)
        elif "Producing " in line:
            m=re.search(r"Producing (.+), processing progress (\d+)/(\d+)\.",line)
            if not m or int(m[3])!=3:raise Unsupported(line)
            apps[coord(line)]=Appliance([],m[1],int(m[3])-int(m[2]))
        else:raise Unsupported(line)
    if len(members)!=2 or members[0].p[0]!=3 or members[1].p[0]!=1:raise Unsupported("member geometry")
    leaf=set(x for ins,a,out in recipes for x in ins)-{out for ins,a,out in recipes}
    w=World(members,apps,counters,recipes,leaf,dish,counters_allowed,recipes[-1][2],plating)
    present=[m.hold for m in members if m.hold]+list(counters.values())+[x for a in apps.values() for x in (a.items if a.product is None else [a.product])]
    for item in present:w.available-=w.ancestry(item)
    return w


def parse_goal(p):
    question=section(p,"Question","Options")
    m=re.search(r'"([^"]+)"',question)
    if not m:raise Unsupported("goal")
    text=m[1].replace(" (completion also satisfies this condition)","")
    clauses=re.split(r" and (?=the chef is holding|counter \(|at least one shared counter)",text)
    goals=[]
    for g in clauses:
        if g.startswith("the first serving of ") and g.endswith("successfully delivered"): goals.append(("deliver",None,None));continue
        m=re.fullmatch(r"the (pot|oven|blender|chopping board) has started (?:producing|baking|boiling|chopping|blending) the (.+)",g)
        if m:goals.append(("process",APPS[m[1]],m[2]));continue
        m=re.fullmatch(r"the chef is holding the (.+)",g)
        if m:goals.append(("hold",0,m[1]));continue
        m=re.fullmatch(r"counter "+COORD+r" holds the (.+)",g)
        if m:goals.append(("counter",(int(m[1]),int(m[2])),m[3]));continue
        m=re.fullmatch(r"at least one shared counter holds the (.+)",g)
        if m:goals.append(("shared",None,m[1]));continue
        raise Unsupported(g)
    return goals


def attained(w,goals):
    for kind,x,y in goals:
        if kind=="deliver":z=w.delivered
        elif kind=="process":z=w.apps[x].product==y
        elif kind=="hold":z=w.members[x].hold==y
        elif kind=="counter":z=w.counters.get(x)==y
        elif kind=="shared":z=any(w.counters.get(c)==y for c in SHARED)
        else:raise Unsupported(kind)
        if not z:return False
    return True


def parse_program(text):
    if text.strip() in ("Wait","Wait."):return []
    cmds=[]
    for s in text.strip().removesuffix(".").split("; "):
        if s.startswith("Go to and face "):cmds.append(("nav",coord(s),None))
        elif s.startswith("Wait until "):
            m=re.fullmatch(r"Wait until the (.+) (?:is|are|has|have) (present|finished processing) at (?:the )?.+? "+COORD,s)
            if not m:raise Unsupported(s)
            cmds.append(("wait",(int(m[3]),int(m[4])),(m[1],m[2])))
        elif s.startswith("Retrieve "):cmds.append(("retrieve",None,s[9:]))
        elif s=="Put down the held item":cmds.append(("put",None,None))
        elif s=="Pick up the item at this location":cmds.append(("pickup",None,None))
        elif s=="Start processing":cmds.append(("start",None,None))
        elif s=="Plate the finished food":cmds.append(("plate",None,None))
        elif s=="Deliver the finished food":cmds.append(("deliver",None,None))
        else:raise Unsupported(s)
    return cmds


def get_options(p):
    opts=re.split(r"(?m)^([A-D])\.\s*\n",p.split("[Options]",1)[1].strip())
    if len(opts)!=9:raise Unsupported("options")
    options={}
    for i in range(1,len(opts),2):
        m=re.fullmatch(r"Chef: (.+)\nAssistant: (.+)",opts[i+1].strip())
        if not m:raise Unsupported("member programs")
        options[opts[i]]=(parse_program(m[1]),parse_program(m[2]))
    return options


def condition(w,loc,item,status):
    if loc in w.apps:
        a=w.apps[loc]
        return a.product==item and a.left==0 if status=="finished processing" else item in a.items or (a.product==item and a.left==0)
    return status=="present" and w.counters.get(loc)==item


def next_action(w,m,program,nav):
    while m.i<len(program):
        kind,loc,x=program[m.i]
        if kind=="nav":
            step=nav(m.p,m.d,loc)
            if step is None:m.i+=1;continue
            return ("move",step,None)
        if kind=="wait":
            if condition(w,loc,*x):m.i+=1;continue
            return ("wait",None,None)
        return kind,front(m.p,m.d),x
    return ("wait",None,None)


def interact(w,m,action,mutate):
    k,loc,x=action
    if k in ("wait","move"):return True
    h=m.hold
    a=w.apps.get(loc)
    if k=="put" and h and not h.startswith("plated:"):
        if loc in w.counters_allowed and loc not in w.counters:
            if mutate:w.counters[loc]=h;m.hold=None
            return True
        if a and a.product is None and any(loc==app and h in ins and set(a.items+[h])<=set(ins) and h not in a.items for ins,app,out in w.recipes):
            if mutate:a.items.append(h);m.hold=None
            return True
    if k in ("pickup","retrieve") and h is None:
        item=None
        if loc in w.counters_allowed:item=w.counters.get(loc)
        elif loc==DISH and w.dish_available:item="empty dish"
        elif loc==SUPPLY and k=="retrieve" and x in w.available:item=x
        elif a and a.product and not a.left:item=a.product
        if item and (k=="pickup" or x==item):
            if mutate:
                m.hold=item
                if loc in w.counters_allowed:del w.counters[loc]
                elif loc==DISH:w.dish_available=False
                elif loc==SUPPLY:w.available.remove(item)
                elif a:a.product=None
            return True
    if k=="start" and a and a.product is None:
        candidates=[out for ins,app,out in w.recipes if app==loc and sorted(ins)==sorted(a.items)]
        if len(candidates)==1:
            if mutate:a.items.clear();a.product=candidates[0];a.left=3
            return True
    if k=="plate" and w.plating and h=="empty dish" and a and a.product==w.final and not a.left:
        if mutate:m.hold="plated:"+w.final;a.product=None
        return True
    if k=="deliver" and loc==DELIVERY and h==("plated:"+w.final if w.plating else w.final):
        if mutate:m.hold=None;w.delivered=True
        return True
    return False


def snapshot(w):
    return ([ (m.p,m.d,m.hold,m.i) for m in w.members],
            sorted((k,tuple(a.items),a.product,a.left) for k,a in w.apps.items()),
            sorted(w.counters.items()),sorted(w.available),w.dish_available,w.delivered)


def simulate(p,programs,goals,nav=navigation):
    w=parse_world(p)
    if attained(w,goals):return (0,"reached")
    for step in range(1,513):
        before=snapshot(w)
        try:actions=[next_action(w,m,pr,nav) for m,pr in zip(w.members,programs,strict=True)]
        except Invalid:return (None,"invalid")
        # Both availability and wait readiness read the start of the joint step.
        legal=[interact(w,m,a,False) for m,a in zip(w.members,actions)]
        for i,(m,a) in enumerate(zip(w.members,actions)):
            k,loc,x=a
            if k in ("move","wait"):continue
            counter_exception=i==1 and loc in w.counters_allowed and k in ("pickup","put","retrieve")
            if not legal[i] and not counter_exception:return (None,"invalid")
            applied=interact(w,m,a,True)
            if not applied and not (counter_exception and legal[i]):return (None,"invalid")
            m.i+=1
        for m,a in zip(w.members,actions):
            if a[0]=="move":m.p,m.d=move(m.p,a[1])
        for a in w.apps.values():
            if a.left:a.left-=1
        if attained(w,goals):return step,"reached"
        if snapshot(w)==before:return None,"deadlock"
    return None,"cap"


def score_prompt(p,nav=navigation):
    try:
        goals=parse_goal(p);opts=get_options(p)
        outcomes={k:simulate(p,pr,goals,nav) for k,pr in opts.items()}
    except (Unsupported,IndexError,KeyError,ValueError) as e:
        return {"error":str(e),"choice":None,"outcomes":None,"shortest_commands":None}
    n={k:sum(len(x) for x in v) for k,v in opts.items()}
    best=min(n.values());short=next(k for k in LETTERS if n[k]==best)
    valid={k:v[0] for k,v in outcomes.items() if v[0] is not None}
    win=[k for k,v in valid.items() if v==min(valid.values())] if valid else []
    choice=win[0] if len(win)==1 and not any(v[1]=="cap" for v in outcomes.values()) else None
    return {"choice":choice,"outcomes":outcomes,"shortest_commands":short,"error":None}


def main():
    raw=Path(sys.argv[1]).read_bytes();assert hashlib.sha256(raw).hexdigest()==INPUT_SHA
    rows=[json.loads(l) for l in raw.splitlines()]
    decisions=[];start=time.process_time()
    for r in rows:
        if SHORT not in r["prompt"]:continue
        result=score_prompt(r["prompt"])
        decisions.append({"id":r["id"],**result})
    elapsed=time.process_time()-start
    out=json.dumps(decisions,separators=(",",":"),sort_keys=True).encode()
    Path(sys.argv[2]).write_bytes(out)
    print(json.dumps({"rows":len(decisions),"process_cpu_s":elapsed,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"receipt_sha256":hashlib.sha256(out).hexdigest()}))


if __name__=="__main__":main()
