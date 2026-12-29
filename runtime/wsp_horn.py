"""Finite unary Horn clauses with explicit signed literals and open-world answers."""
from dataclasses import dataclass
import re
import numpy as np

PROP=r'(?:not )?[a-z]+'
NAME=r'[A-Z][a-z]+'
def literal(name,prop):
    neg=prop.startswith('not ')
    return (name,prop[4:] if neg else prop,neg)
def atom(s):
    m=re.fullmatch(rf'({NAME}) is ({PROP})',s)
    if not m:raise ValueError('atom')
    return literal(*m.groups())
def sentences(text):
    if not text.endswith('.'):raise ValueError('punctuation')
    return text[:-1].split('. ')
def parse(theory,questions):
    facts=set();templates=[];ground=[]
    for s in sentences(theory):
        if s.startswith('If '):
            lhs,rhs=s[3:].split(' then ')
            h=re.fullmatch(rf'(someone|something) is ({PROP}(?: and {PROP})*)',lhs)
            if h:
                who,body=h.groups();pronoun='they are' if who=='someone' else 'it is'
                m=re.fullmatch(rf'{pronoun} ({PROP})',rhs)
                if not m:raise ValueError('conclusion')
                templates.append((body.split(' and '),m.group(1)))
            else:ground.append((tuple(atom(x) for x in lhs.split(' and ')),atom(rhs)))
        else:
            m=re.fullmatch(rf'(?:All )?({PROP}(?:, {PROP})*) (?:people|things) are ({PROP})',s)
            if m:
                lhs,rhs=m.groups();templates.append((lhs.lower().split(', '),rhs))
            else:
                m=re.fullmatch(rf'((?:Not )?[A-Z][a-z]*(?:, {PROP})*) (?:people|things) are ({PROP})',s)
                if m:
                    lhs,rhs=m.groups();templates.append((lhs.lower().split(', '),rhs))
                else:facts.add(atom(s))
    queries=tuple(atom(q.removesuffix('.')) for q in questions)
    names=sorted({a[0] for a in facts|set(queries)}|{x[0] for premises,head in ground for x in (*premises,head)})
    for body,head in templates:
        for n in names:ground.append((tuple(literal(n,x) for x in body),literal(n,head)))
    atoms=set(facts)|set(queries)|{a for body,h in ground for a in (*body,h)}
    atoms|={(n,p,not neg) for n,p,neg in atoms}
    return tuple(sorted(atoms)),frozenset(facts),tuple(ground),queries

def direct(facts,rules):
    state=set(facts);trace=[frozenset(state)]
    while True:
        updated=state|{head for body,head in rules if all(p in state for p in body)}
        trace.append(frozenset(updated))
        if updated==state:return trace
        state=updated
@dataclass(frozen=True)
class Weights:
    read:np.ndarray
    bias:np.ndarray
    write:np.ndarray

def compile_rules(atoms,rules,dtype=np.float32):
    index={a:i for i,a in enumerate(atoms)}
    read=np.zeros((len(atoms),len(rules)),dtype=dtype);bias=np.zeros(len(rules),dtype=dtype);write=np.zeros((len(rules),len(atoms)),dtype=dtype)
    for j,(body,head) in enumerate(rules):
        unique=set(body)
        for a in unique:read[index[a],j]=1
        bias[j]=1-len(unique);write[j,index[head]]=1
    return Weights(read,bias,write)

def run(weights,atoms,facts,limit=None):
    state=np.array([a in facts for a in atoms],dtype=weights.read.dtype);trace=[state.copy()]
    for _ in range(len(atoms)+1 if limit is None else limit):
        activation=np.maximum(state@weights.read+weights.bias,0)
        update=state+activation@weights.write
        updated=np.maximum(update,0)-np.maximum(update-1,0)
        trace.append(updated.copy())
        if np.array_equal(updated,state):break
        state=updated
    return np.array(trace)

def label(state,a):
    opposite=(a[0],a[1],not a[2])
    if a in state and opposite in state:return 'Conflict'
    if a in state:return 'True'
    if opposite in state:return 'False'
    return 'Unknown'
