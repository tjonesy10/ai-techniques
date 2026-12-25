"""Exact bounded proof profile, relative to fixed grounded Horn rules."""
from collections import deque
from src.reasoning import closure

def profile(task):
    target=task["query"]
    facts=task["facts"];rules=task["rules"]
    starting=frozenset(f["literal"] for f in facts)
    if target not in closure(task):
        return {"depth":None,"size":None,"mandatory_rules":[],"mandatory_facts":[]}
    enabled=[(frozenset(r["premises"]),r["head"]) for r in rules]
    reached=starting;depth=0
    while target not in reached:
        nxt=reached|{h for ps,h in enabled if ps<=reached}
        if nxt==reached:raise AssertionError("reachability disagreement")
        reached=nxt;depth+=1
    todo=deque([(starting,0)]);seen={starting}
    while todo:
        known,size=todo.popleft()
        if target in known:break
        for ps,h in enabled:
            if h not in known and ps<=known:
                nxt=known|{h}
                if nxt not in seen:seen.add(nxt);todo.append((nxt,size+1))
    else:raise AssertionError("BFS disagreement")
    def mandatory(field,items):
        return sorted(item["id"] for item in items if target not in closure({**task,field:[x for x in items if x["id"]!=item["id"]]}))
    return {"depth":depth,"size":size,"mandatory_rules":mandatory("rules",rules),
            "mandatory_facts":mandatory("facts",facts)}
