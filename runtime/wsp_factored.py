"""Finite signed Datalog, compiled into recurrent Boolean tensor contractions.
No learned weights: stored coefficients are implicit unit conjunctions, reductions
are Boolean existential OR, and the compiled program is a routing descriptor.
"""
from dataclasses import dataclass
import itertools
import json
import numpy as np

# A predicate name identifies a signed predicate, never negation-as-failure.
# Terms: integer constants, or nonempty string variables.
@dataclass(frozen=True)
class Atom:
    predicate: str
    terms: tuple

@dataclass(frozen=True)
class Rule:
    body: tuple
    head: Atom

def validate(n, schema, rules):
    if type(n) is not int or n < 1 or not schema:
        raise ValueError("domain/schema")
    if any(not isinstance(p,str) or type(a) is not int or a not in (1,2) for p,a in schema.items()):
        raise ValueError("predicate")
    for r in rules:
        if not r.body:
            raise ValueError("empty body")
        for a in (*r.body,r.head):
            if a.predicate not in schema or len(a.terms)!=schema[a.predicate]:
                raise ValueError("arity")
            for t in a.terms:
                if not ((type(t) is int and 0<=t<n) or (type(t) is str and t)):
                    raise ValueError("term")
        bound={t for a in r.body for t in a.terms if type(t) is str}
        if not set(t for t in r.head.terms if type(t) is str)<=bound or len(bound)>8:
            raise ValueError("variables")

def compile_plan(n,schema,rules):
    validate(n,schema,rules)
    plans=[]
    names=sorted(schema)
    for r in rules:
        variables=sorted({t for a in r.body for t in a.terms if type(t) is str})
        # Nonnegative term codes are variables, negative codes are constants.
        def encode(a):
            return [names.index(a.predicate),[variables.index(t) if type(t) is str else -1-t for t in a.terms]]
        plans.append([list(map(encode,r.body)),encode(r.head)])
    return json.dumps(plans,separators=(',',':')).encode()

def tensor_trace(n,schema,plan,facts):
    names=sorted(schema)
    state=[np.zeros((n,)*schema[p],dtype=np.bool_) for p in names]
    for p,args in facts:
        state[names.index(p)][args]=True
    plans=json.loads(plan)
    out=[pack(names,state)]
    for _ in range(sum(a.size for a in state)+1):
        updated=[a.copy() for a in state]
        for body,(h,terms) in plans:
            args=[]
            for p,ts in body:
                arr=state[p][tuple(slice(None) if t>=0 else -1-t for t in ts)]
                args.extend((arr,[t for t in ts if t>=0]))
            axes=list(dict.fromkeys(t for t in terms if t>=0))
            val=np.einsum(*args,axes,dtype=np.bool_,optimize=False)
            # Repeated head variables use diagonal scatter; constants fix coordinates.
            grids=np.indices((n,)*len(axes),sparse=True) if axes else ()
            idx=tuple(grids[axes.index(t)] if t>=0 else -1-t for t in terms)
            updated[h][idx] |= val
        out.append(pack(names,updated))
        if out[-1]==out[-2]:
            return out
        state=updated
    raise RuntimeError("closure bound")

def pack(names,state):
    return b''.join(a.astype(np.uint8).tobytes() for a in state)

def lattice(n,schema):
    return tuple((p,x) for p in sorted(schema) for x in itertools.product(range(n),repeat=schema[p]))

def ground(n,schema,rules):
    validate(n,schema,rules)
    result=[]
    for r in rules:
        variables=sorted({t for a in r.body for t in a.terms if isinstance(t,str)})
        for values in itertools.product(range(n),repeat=len(variables)):
            env=dict(zip(variables,values))
            def bind(a):
                return a.predicate,tuple(env[t] if isinstance(t,str) else t for t in a.terms)
            result.append((tuple(map(bind,r.body)),bind(r.head)))
    return tuple(result)

def indexed_trace(n,schema,rules,facts):
    """Conventional relational joins, not Cartesian grounding."""
    validate(n,schema,rules)
    state=set(facts);atoms=lattice(n,schema)
    out=[bytes(a in state for a in atoms)]
    for _ in range(len(atoms)+1):
        idx={p:[] for p in schema}
        for p,ts in state:
            idx[p].append(ts)
        updated=set(state)
        for r in rules:
            envs=[{}]
            for atom in r.body:
                next_env=[]
                for env in envs:
                    for ts in idx[atom.predicate]:
                        e=env.copy()
                        for t,v in zip(atom.terms,ts):
                            if type(t) is int:
                                if t!=v:break
                            elif t in e and e[t]!=v:break
                            else:e[t]=v
                        else:next_env.append(e)
                envs=next_env
                if not envs:break
            for env in envs:
                updated.add((r.head.predicate,tuple(env[t] if type(t) is str else t for t in r.head.terms)))
        out.append(bytes(a in updated for a in atoms))
        if updated==state:return out
        state=updated
    raise RuntimeError("closure bound")
