"""Signed-literal Horn closure with proof and countermodel certificates."""
def negate(lit):
    return lit[1:] if lit.startswith("~") else "~"+lit

def status(pos,neg):
    return { (True,False):"supported",(False,True):"refuted",(True,True):"conflict",(False,False):"unknown"}[(pos,neg)]

def closure(task,weak=False):
    established={}
    for fact in task["facts"]:
        established.setdefault(fact["literal"],("fact",fact["id"]))
    changed=True
    while changed:
        changed=False
        for rule in task["rules"]:
            premises=[p in established for p in rule["premises"]]
            fires=(any(premises) if weak and premises else all(premises))
            if fires and rule["head"] not in established:
                established[rule["head"]]=("rule",rule["id"])
                changed=True
    return established

def classify(task,weak=False):
    h=closure(task,weak)
    return status(task["query"] in h,negate(task["query"]) in h)

def certified(task):
    h=closure(task)
    by_id={r["id"]:r for r in task["rules"]}
    def certificate(target):
        if target not in h:
            return {"kind":"countermodel","literals":sorted(h)}
        steps=[]
        added=set()
        def collect(lit):
            if lit in added: return
            kind,id=h[lit]
            if kind=="rule":
                for p in by_id[id]["premises"]:
                    collect(p)
            steps.append({"kind":kind,"id":id})
            added.add(lit)
        collect(target)
        return {"kind":"proof","steps":steps}
    q=task["query"]
    return {"status":status(q in h,negate(q) in h),"positive":certificate(q),"negative":certificate(negate(q))}
