"""Bounded positive, untyped STRIPS reader; exact unit-cost planning."""
from dataclasses import dataclass
from itertools import product
from heapq import heappush,heappop
import re


@dataclass(frozen=True)
class Action:
    name: tuple
    pre: frozenset
    add: frozenset
    delete: frozenset


def sexpr(text):
    tokens=re.findall(r"\(|\)|[^\s()]+",re.sub(r";[^\n]*","",text.lower()))
    stack=[];root=None
    for t in tokens:
        if t=="(":
            row=[]
            if stack:stack[-1].append(row)
            elif root is not None:raise ValueError("multiple roots")
            else:root=row
            stack.append(row)
        elif t==")":
            if not stack:raise ValueError("unbalanced")
            stack.pop()
        else:
            if not stack:raise ValueError("outside expression")
            stack[-1].append(t)
    if stack or root is None:raise ValueError("unbalanced")
    return root


def atoms(expr):
    if type(expr)!=list or not expr:raise ValueError("atom")
    rows=expr[1:] if expr[0]=="and" else [expr]
    if any(type(r)!=list or not r or any(type(x)!=str for x in r) for r in rows):raise ValueError("positive atom")
    return [tuple(r) for r in rows]


def parse(domain,problem):
    d,p=sexpr(domain),sexpr(problem)
    if d[0]!="define" or p[0]!="define" or d[1][0]!="domain" or p[1][0]!="problem":raise ValueError("define")
    by={x[0]:x[1:] for x in p[2:]}
    if set(by)!={":domain",":objects",":init",":goal"} or by[":domain"]!=d[1][1:]:raise ValueError("problem sections")
    objects=tuple(sorted(by[":objects"]))
    if not 1<=len(objects)<=6 or len(set(objects))!=len(objects) or any(not re.fullmatch(r"[a-z][a-z0-9_-]*",x) for x in objects):raise ValueError("objects")
    req=[x for x in d[2:] if x[0]==":requirements"]
    if req!=[[":requirements",":strips"]]:raise ValueError("unsupported domain")
    defs=[x for x in d[2:] if x[0]==":predicates"]
    if len(defs)!=1:raise ValueError("predicates")
    arity={x[0]:len(x)-1 for x in defs[0][1:]}
    def validate(atom,allowed):
        if atom[0] not in arity or len(atom)-1!=arity[atom[0]] or any(x not in allowed for x in atom[1:]):raise ValueError("predicate or argument")
        return atom
    actions=[]
    for row in d[2:]:
        if row[0] in (":requirements",":predicates"):continue
        if row[0]!=":action" or len(row)!=8:raise ValueError("action syntax")
        name=row[1];fields=dict(zip(row[2::2],row[3::2]))
        if set(fields)!={":parameters",":precondition",":effect"}:raise ValueError("action fields")
        args=fields[":parameters"]
        if len(args)>3 or len(set(args))!=len(args) or any(not x.startswith("?") for x in args):raise ValueError("parameters")
        pre=atoms(fields[":precondition"])
        eff=fields[":effect"]
        if eff[0]!="and":raise ValueError("effects")
        add=[];delete=[]
        for a in eff[1:]:
            if a[0]=="not" and len(a)==2:delete.extend(atoms(a[1]))
            else:add.extend(atoms(a))
        for atom in pre+add+delete:validate(atom,set(args)|set(objects))
        for values in product(objects,repeat=len(args)):
            if len(set(values))<len(values):continue # distinct parameters, explicit Blocksworld bound
            bindings=dict(zip(args,values))
            def ground(rows):return frozenset(tuple(bindings.get(x,x) for x in a) for a in rows)
            actions.append(Action((name,*values),ground(pre),ground(add),ground(delete)))
    if len({a.name for a in actions})!=len(actions):raise ValueError("duplicate action")
    init=frozenset(validate(tuple(a),objects) for a in by[":init"])
    goal=frozenset(validate(a,objects) for a in atoms(by[":goal"][0]))
    return objects,init,goal,tuple(sorted(actions,key=lambda a:a.name))


def apply(state,action):
    if not action.pre<=state:raise ValueError("precondition")
    return (state-action.delete)|action.add


def hmax(state,goal,actions):
    """Admissible delete-relaxed max cost with unit actions and positive preconditions."""
    costs={a:0 for a in state}
    changed=True
    while changed:
        changed=False
        for a in actions:
            if not all(p in costs for p in a.pre):continue
            cost=1+max((costs[p] for p in a.pre),default=0)
            for f in a.add:
                if cost<costs.get(f,float("inf")):costs[f]=cost;changed=True
    return max((costs.get(g,float("inf")) for g in goal),default=0)


def search(init,goal,actions,heuristic=False,limit=100000):
    count=0;serial=0
    best={init:0};q=[(hmax(init,goal,actions) if heuristic else 0,0,0,init,())]
    expanded=0;generated=0
    while q:
        _,g,_,s,plan=heappop(q)
        if best[s]!=g:continue
        if goal<=s:return {"plan":plan,"expanded":expanded,"generated":generated}
        expanded+=1
        if expanded>limit:raise TimeoutError("node limit")
        for a in actions:
            if not a.pre<=s:continue
            generated+=1;t=apply(s,a)
            if g+1>=best.get(t,float("inf")):continue
            h=hmax(t,goal,actions) if heuristic else 0
            if h==float("inf"):continue
            best[t]=g+1;serial+=1
            heappush(q,(g+1+h,g+1,serial,t,plan+(a.name,)))
    return {"plan":None,"expanded":expanded,"generated":generated}


def replay(state,goal,actions,plan):
    by={a.name:a for a in actions}
    for i,step in enumerate(plan):
        a=by.get(tuple(step))
        if a is None or not a.pre<=state:return {"valid":False,"first_error":i,"goal":False,"state":state}
        state=apply(state,a)
    return {"valid":True,"first_error":None,"goal":goal<=state,"state":state}
