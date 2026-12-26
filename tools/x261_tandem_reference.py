"""Independent transition kernel over parsed state. Does not use candidate transitions.

Parser, geometry constants and source recipe adapter are shared. Navigation
uses direct one-column pose geometry; state transitions use copied dictionaries
and functional effects instead of the mutable candidate World methods.
"""
import copy
from tools import x260_tandem_short as b
from tools.x261_tandem_empty import EMPTY_TOKEN, options


def state_of(w):
    return {"agents":[[m.p,m.d,m.hold,0] for m in w.members],
            "devices":{k:(tuple(a.items),a.product,a.left) for k,a in w.apps.items()},
            "counters":dict(w.counters),"raw":set(w.available),"dish":w.dish_available,"delivered":False}


def goal(s,g):
    for kind,where,item in g:
        if kind=="deliver":
            if not s["delivered"]:return False
        elif kind=="process":
            if s["devices"][where][1]!=item:return False
        elif kind=="hold":
            if s["agents"][where][2]!=item:return False
        elif kind=="counter":
            if s["counters"].get(where)!=item:return False
        elif kind=="shared":
            if not any(k in b.SHARED and v==item for k,v in s["counters"].items()):return False
        else:raise ValueError(kind)
    return True


def ready(s,loc,item,status,allowed):
    if loc in s["devices"]:
        ins,out,t=s["devices"][loc]
        if item==EMPTY_TOKEN:return not ins and out is None and not t
        if status=="finished processing":return out==item and t==0
        return item in ins or (out==item and t==0)
    if item==EMPTY_TOKEN:return loc in allowed and loc not in s["counters"]
    return status=="present" and s["counters"].get(loc)==item


def effect(s,agent,act,w):
    """Return a small state update description, or None for illegal."""
    kind,loc,item=act
    hold=s["agents"][agent][2]
    app=s["devices"].get(loc)
    cnt=s["counters"]
    if kind in ("move","wait"):return []
    if kind=="put":
        if hold is None or hold.startswith("plated:"):return None
        if loc in w.counters_allowed and loc not in cnt:return [("counter_set",loc,hold),("hold",agent,None)]
        if app is not None and app[1] is None:
            nxt=app[0]+(hold,)
            if len(nxt)==len(set(nxt)) and any(a==loc and set(nxt).issubset(set(ins)) for ins,a,out in w.recipes):
                return [("device",loc,(nxt,None,0)),("hold",agent,None)]
        return None
    if kind in ("pickup","retrieve"):
        if hold is not None:return None
        choices=[]
        if loc in w.counters_allowed and loc in cnt:choices=[(cnt[loc],("counter_delete",loc,None))]
        elif loc==b.SUPPLY and kind=="retrieve" and item in s["raw"]:choices=[(item,("raw_delete",item,None))]
        elif loc==b.DISH and s["dish"]:choices=[("empty dish",("dish",None,False))]
        elif app is not None and app[1] is not None and app[2]==0:choices=[(app[1],("device",loc,((),None,0)))]
        if not choices:return None
        chosen,update=choices[0]
        if kind=="retrieve" and chosen!=item:return None
        return [update,("hold",agent,chosen)]
    if kind=="start":
        if app is None or app[1] is not None:return None
        possible=[out for ins,a,out in w.recipes if a==loc and sorted(ins)==sorted(app[0])]
        if len(possible)!=1:return None
        return [("device",loc,((),possible[0],3))]
    if kind=="plate":
        if w.plating and hold=="empty dish" and app is not None and app[1]==w.final and not app[2]:
            return [("hold",agent,"plated:"+w.final),("device",loc,((),None,0))]
        return None
    if kind=="deliver":
        if loc==b.DELIVERY and hold==("plated:"+w.final if w.plating else w.final):
            return [("hold",agent,None),("delivered",None,True)]
        return None
    raise ValueError(kind)


def apply(s,changes):
    for op,k,v in changes:
        if op=="counter_set":s["counters"][k]=v
        elif op=="counter_delete":del s["counters"][k]
        elif op=="raw_delete":s["raw"].remove(k)
        elif op=="device":s["devices"][k]=v
        elif op=="hold":s["agents"][k][2]=v
        elif op in ("dish","delivered"):s[op]=v
        else:raise ValueError(op)


def propose(s,idx,program,allowed):
    agent=s["agents"][idx]
    p,d,hold,i=agent
    while i<len(program):
        k,loc,v=program[i]
        if k=="nav":
            # One adjacent reachable pose for the target in this corridor.
            poses=[(x,y,face) for x,y in b.FLOOR if x==p[0] for face,(dx,dy) in b.DIRS.items() if (x+dx,y+dy)==loc]
            if len(poses)!=1:raise b.Invalid("unreachable target")
            _,y,face=poses[0]
            if y!=p[1]:return ("move","down" if y>p[1] else "up",None),i
            if d!=face:return ("move",face,None),i
        elif k=="wait":
            if not ready(s,loc,*v,allowed):return ("wait",None,None),i
        else:
            dx,dy=b.DIRS[d]
            return (k,(p[0]+dx,p[1]+dy),v),i
        i+=1
    return ("wait",None,None),i


def simulate(p,programs,g):
    w=b.parse_world(p)
    s=state_of(w)
    if goal(s,g):return (0,"reached")
    for t in range(1,513):
        old=copy.deepcopy(s)
        try:proposals=[propose(old,i,pr,w.counters_allowed) for i,pr in enumerate(programs)]
        except b.Invalid:return (None,"invalid")
        acts=[a for a,i in proposals]
        available=[effect(old,i,a,w) for i,a in enumerate(acts)]
        for i,(a,cursor) in enumerate(proposals):
            s["agents"][i][3]=cursor
            kind,loc,_=a
            if kind in ("wait","move"):continue
            prior=available[i]
            interaction=effect(s,i,a,w)
            exception=i==1 and loc in w.counters_allowed and kind in ("pickup","put","retrieve")
            if prior is None and not exception:return (None,"invalid")
            if interaction is None:
                if not (exception and prior is not None):return (None,"invalid")
            else:apply(s,interaction)
            s["agents"][i][3]+=1
        for i,a in enumerate(acts):
            if a[0]=="move":
                agent=s["agents"][i]
                dx,dy=b.DIRS[a[1]]
                q=(agent[0][0]+dx,agent[0][1]+dy)
                if q in b.FLOOR:agent[0]=q
                agent[1]=a[1]
        for loc,(ins,out,left) in tuple(s["devices"].items()):
            s["devices"][loc]=(ins,out,max(0,left-1))
        if goal(s,g):return t,"reached"
        if s==old:return None,"deadlock"
    return None,"cap"


def score(p):
    try:
        g=b.parse_goal(p);opts=options(p)
        durations={k:simulate(p,pr,g) for k,pr in opts.items()}
    except (b.Unsupported,IndexError,KeyError,ValueError) as e:
        return {"choice":None,"outcomes":None,"shortest_commands":None,"error":str(e)}
    valid=[(t,k) for k,(t,s) in durations.items() if s=="reached"]
    ordered=sorted(valid)
    choice=ordered[0][1] if ordered and (len(ordered)==1 or ordered[1][0]>ordered[0][0]) and all(v[1]!="cap" for v in durations.values()) else None
    short=min(opts,key=lambda k:(sum(len(pr) for pr in opts[k]),k))
    return {"choice":choice,"outcomes":durations,"shortest_commands":short,"error":None}
