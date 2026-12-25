"""Produce proof trees or finite countermodels from a text-bound ground theory."""
from collections import Counter
from dataclasses import dataclass
import hashlib
from src.logic_grounding import parse_context,compile_rule_context,VARIABLE,MAX_VARIABLES


@dataclass(frozen=True)
class GroundProblem:
    digest: str
    clauses: tuple
    origins: tuple
    atoms: tuple
    query: int


def ground(context):
    rules,query,constants=parse_context(context)
    ids={};clauses=[];origins=[]
    def lit(atom,constant=None):
        key=(atom.predicate,tuple(constant if a==VARIABLE else a for a in atom.args))
        if key not in ids:ids[key]=len(ids)+1
        return ids[key] if atom.positive else -ids[key]
    # Sentence indices count non-empty, period-separated premise sentences.
    for sentence,(pre,head,universal) in enumerate(rules,1):
        for c in constants if universal else (None,):
            clauses.append(tuple(dict.fromkeys(tuple(-lit(a,c) for a in pre)+(lit(head,c),))))
            origins.append((sentence,c))
    q=lit(query)
    if len(ids)>MAX_VARIABLES:raise ValueError("ground variable bound")
    # Ordering consistency with earlier compiler, not an independent NL proof.
    n,raw,goal=compile_rule_context(context)
    assert n==len(ids) and q==goal and clauses==[tuple(dict.fromkeys(c)) for c in raw]
    return GroundProblem(hashlib.sha256(context.encode()).hexdigest(),tuple(clauses),tuple(origins),tuple(ids),q)


def formula(problem,side):
    if side not in ("not_query","query"):raise ValueError("side")
    lit=-problem.query if side=="not_query" else problem.query
    return problem.clauses+((lit,),),problem.origins+((0,None),)


def produce(problem,side,limit=100000):
    clauses,origins=formula(problem,side)
    visited=0
    def recur(assignment):
        nonlocal visited
        visited+=1
        if visited>limit:raise TimeoutError("proof node budget")
        a=dict(assignment);units=[]
        while True:
            remaining=[];forced=None
            for i,c in enumerate(clauses):
                if any(a.get(abs(lit))==(lit>0) for lit in c):
                    continue
                un=tuple(lit for lit in c if abs(lit) not in a)
                if not un:
                    return False,{"u":units,"conflict":i}
                remaining.append(un)
                if len(un)==1 and forced is None:forced=(un[0],i)
            if not remaining:
                return True,"".join("1" if a.get(i,False) else "0" for i in range(1,len(problem.atoms)+1))
            if forced is None:break
            lit,i=forced;units.append([lit,i]);a[abs(lit)]=lit>0
        freq=Counter(abs(lit) for c in remaining for lit in c)
        v=min(freq,key=lambda x:(-freq[x],x))
        false_ok,false_result=recur(a|{v:False})
        if false_ok:return True,false_result
        true_ok,true_result=recur(a|{v:True})
        if true_ok:return True,true_result
        return False,{"u":units,"split":v,"false":false_result,"true":true_result}
    sat,payload=recur({})
    cert={"version":1,"context_sha":problem.digest,"side":side,"kind":"sat" if sat else "unsat"}
    if sat:
        cert["bits"]=payload
    else:
        used=set()
        def collect(node):
            used.update(idx for _,idx in node["u"])
            if "conflict" in node:used.add(node["conflict"])
            else:collect(node["false"]);collect(node["true"])
        collect(payload)
        cert["proof"]=payload
        cert["cites"]=[[i,*origins[i]] for i in sorted(used)]
    return cert,visited


def named_model(problem,bits):
    if len(bits)!=len(problem.atoms) or set(bits)-{"0","1"}:
        raise ValueError("assignment")
    return [{"predicate":p,"arguments":list(args),"true":b=="1"} for (p,args),b in zip(problem.atoms,bits)]
