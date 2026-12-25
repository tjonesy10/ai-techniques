"""Constructive public cases. Expected answers are specified independently of the policies."""
import copy
import random

def event(id, effective, observed, value=None, op="set", target=None, key="k"):
    row = dict(id=id, key=key, effective_at=effective, observed_at=observed, op=op)
    if op == "set":
        row["value"] = value
    if target is not None:
        row["target"] = target
    return row

def gold(status, value=None, evidence=()):
    return dict(status=status, value=value, evidence=list(evidence))

a = event("a", 1, 1, "red")
b = event("b", 2, 2, "blue")
c = event("c", 2, 3, "green")
r = event("r", 3, 3, op="retract", target="b")
TEMPLATES = [
    ("current", [a,b], "snapshot", 5, 5, True, gold("known","blue",["b"])),
    ("prior", [a,b], "prior", 5, 5, True, gold("known","red",["a"])),
    ("rollback", [a,b,r], "snapshot", 5, 5, True, gold("known","red",["a"])),
    ("rollback-prior", [a,b,r], "prior", 5, 5, True, gold("unknown")),
    ("conflict-resolved", [a,b,c,r], "snapshot", 5, 5, True, gold("known","green",["c"])),
    ("conflict", [a,b,c], "snapshot", 5, 5, True, gold("conflict",evidence=["b","c"])),
    ("before-observing-retraction", [a,b,event("r",3,6,op="retract",target="b")], "snapshot", 5, 5, True, gold("known","blue",["b"])),
    ("before-effective-retraction", [a,b,event("r",6,3,op="retract",target="b")], "snapshot", 5, 5, True, gold("known","blue",["b"])),
    ("retained-prior", [a,b,r,event("d",4,4,"orange")], "prior", 5, 5, True, gold("known","red",["a"])),
    ("type-conflict", [event("i",2,2,1),event("j",2,2,True)], "snapshot", 5, 5, True, gold("conflict",evidence=["i","j"])),
    ("corroborated", [a,b,event("c",2,3,"blue")], "snapshot", 5, 5, True, gold("known","blue",["b","c"])),
    ("withheld", [a,b,event("w",1,3,op="withhold")], "snapshot", 5, 5, True, gold("withheld")),
    ("denied", [a,b,r], "snapshot", 5, 5, False, gold("denied")),
    ("prior-conflict", [a,b,c,event("d",4,4,"orange")], "prior", 5, 5, True, gold("conflict",evidence=["b","c"])),
    ("foreign-retraction", [a,b,event("r",3,3,op="retract",target="b",key="other")], "snapshot", 5, 5, True, gold("known","blue",["b"])),
    ("restored", [a,b,r,event("d",4,4,"blue")], "snapshot", 5, 5, True, gold("known","blue",["d"])),
]

def cases():
    for name, events, kind, as_of, cutoff, allowed, expected in TEMPLATES:
        for seed in range(8):
            rng = random.Random(seed)
            prefix = f"{name}-{seed}-"
            shift = 100 * seed
            events2 = []
            for e in copy.deepcopy(events):
                e["id"] = prefix + e["id"]
                e["key"] = prefix + e["key"]
                e["effective_at"] += shift
                e["observed_at"] += shift
                if "target" in e:
                    e["target"] = prefix + e["target"]
                events2.append(e)
            for i in range(5):
                events2.append(event(prefix+f"noise{i}", shift+1+i, shift+1+i, f"noise{i}", key=prefix+f"irrelevant{i}"))
            rng.shuffle(events2)
            result = copy.deepcopy(expected)
            result["evidence"] = [prefix + x for x in result["evidence"]]
            yield dict(id=f"{name}-{seed}", template=name, events=events2,
                       query=dict(key=prefix+"k", kind=kind, as_of=as_of+shift,
                                  known_through=cutoff+shift, allowed_keys=[prefix+"k"] if allowed else []),
                       expected=result)
