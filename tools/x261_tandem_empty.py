"""Extend X260 with explicit empty-location wait, preserving original scorer."""
import hashlib
import json
import re
import resource
import sys
import time
from pathlib import Path
from tools import x260_tandem_short as base

EMPTY_TOKEN="__EMPTY_LOCATION__"


def options(p):
    # Translate one observed source template to a reserved typed predicate.
    a,b=p.split("[Options]",1)
    pattern=r"Wait until the ([^;\n]+? "+base.COORD+r") is empty"
    rewritten=re.sub(pattern,lambda m:"Wait until the "+EMPTY_TOKEN+" is present at the "+m[1],b)
    return base.get_options(a+"[Options]"+rewritten)


def ready(w,loc,item,status):
    if item!=EMPTY_TOKEN:
        return base.condition(w,loc,item,status)
    if loc in w.apps:
        a=w.apps[loc]
        return not a.items and a.product is None and a.left==0
    return loc in w.counters_allowed and loc not in w.counters


def next_action(w,m,program):
    while m.i<len(program):
        kind,loc,x=program[m.i]
        if kind=="nav":
            step=base.navigation(m.p,m.d,loc)
            if step is None:m.i+=1;continue
            return ("move",step,None)
        if kind=="wait":
            if ready(w,loc,*x):m.i+=1;continue
            return ("wait",None,None)
        return kind,base.front(m.p,m.d),x
    return ("wait",None,None)


def simulate(p,programs,goals):
    w=base.parse_world(p)
    if base.attained(w,goals):return (0,"reached")
    for step in range(1,513):
        before=base.snapshot(w)
        try: actions=[next_action(w,m,pr) for m,pr in zip(w.members,programs,strict=True)]
        except base.Invalid:return (None,"invalid")
        legal=[base.interact(w,m,a,False) for m,a in zip(w.members,actions)]
        for i,(m,a) in enumerate(zip(w.members,actions)):
            k,loc,x=a
            if k in ("move","wait"):continue
            exception=i==1 and loc in w.counters_allowed and k in ("pickup","put","retrieve")
            if not legal[i] and not exception:return (None,"invalid")
            applied=base.interact(w,m,a,True)
            if not applied and not (exception and legal[i]):return (None,"invalid")
            m.i+=1
        for m,a in zip(w.members,actions):
            if a[0]=="move":m.p,m.d=base.move(m.p,a[1])
        for a in w.apps.values():
            if a.left:a.left-=1
        if base.attained(w,goals):return step,"reached"
        if base.snapshot(w)==before:return None,"deadlock"
    return None,"cap"


def score(p):
    try:
        goals=base.parse_goal(p);opts=options(p)
        outcomes={k:simulate(p,pr,goals) for k,pr in opts.items()}
    except (base.Unsupported,IndexError,KeyError,ValueError) as e:
        return {"error":str(e),"choice":None,"outcomes":None,"shortest_commands":None}
    n={k:sum(len(x) for x in v) for k,v in opts.items()}
    short=next(k for k in base.LETTERS if n[k]==min(n.values()))
    valid={k:v[0] for k,v in outcomes.items() if v[0] is not None}
    win=[k for k,v in valid.items() if v==min(valid.values())] if valid else []
    return {"choice":win[0] if len(win)==1 and not any(v[1]=="cap" for v in outcomes.values()) else None,
            "outcomes":outcomes,"shortest_commands":short,"error":None}


def main():
    raw=Path(sys.argv[1]).read_bytes();assert hashlib.sha256(raw).hexdigest()==base.INPUT_SHA
    rows=[json.loads(x) for x in raw.splitlines()]
    start=time.process_time()
    receipts=[{"id":r["id"],**score(r["prompt"])} for r in rows if base.SHORT in r["prompt"]]
    sec=time.process_time()-start
    out=json.dumps(receipts,separators=(",",":"),sort_keys=True).encode()
    Path(sys.argv[2]).write_bytes(out)
    print(json.dumps({"rows":len(receipts),"process_cpu_s":sec,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"receipt_sha256":hashlib.sha256(out).hexdigest()}))


if __name__=="__main__":main()
