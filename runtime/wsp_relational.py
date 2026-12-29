"""Controlled ProofWriter relational English; signed finite Horn rules.

The supported language has at most one universal subject variable per rule.
Predicate keys include their constant object for binary predicates.
This is a parser and grounding compiler, not learned language understanding.
"""
import re
from runtime.wsp_horn import sentences

ENTITY = r'the (?:bald eagle|bear|cat|cow|dog|lion|mouse|rabbit|squirrel|tiger)'
SUBJECT = rf'(?:{ENTITY}|someone|something|they|it)'
LITERAL = re.compile(rf'({SUBJECT}) (is|are|(?:(?:does|do) not )?(?:chase|eat|like|need|see|visit)s?) (.+)')
VAR = '$x'
VERBS = {'chase', 'eat', 'like', 'need', 'see', 'visit'}
PROPS = {'big','blue','cold','green','kind','nice','red','rough','round','young'}
def parse_atom(text, allow_variable=False):
    text=text.lower()
    m=LITERAL.fullmatch(text)
    if not m:raise ValueError('literal')
    subject,verb,tail=m.groups()
    if subject in ('someone','something','they','it'):
        if not allow_variable:raise ValueError('variable outside rule')
        subject=VAR
    if verb in ('is','are'):
        neg=tail.startswith('not ')
        p=tail[4:] if neg else tail
        if p not in PROPS:raise ValueError('property')
        return subject,('property',p),neg
    neg=verb.startswith(('does not ','do not '))
    base=verb.split()[-1]
    if not neg and base.endswith('s'):base=base[:-1]
    if base not in VERBS or not re.fullmatch(ENTITY,tail):raise ValueError('relation')
    return subject,(base,tail),neg

def parse(theory,questions):
    facts=set();templates=[];query=tuple(parse_atom(x.removesuffix('.')) for x in questions)
    for line in sentences(theory):
        if line.startswith('If '):
            a,b=line[3:].split(' then ')
            body=[]
            for part in a.split(' and '):
                if part.removeprefix('not ') in PROPS and body and body[-1][1][0]=='property':
                    body.append((body[-1][0],('property',part.removeprefix('not ')),part.startswith('not ')))
                else:body.append(parse_atom(part,True))
            body=tuple(body)
            head=parse_atom(b,True)
            if head[0]==VAR and not any(x[0]==VAR for x in body):raise ValueError('unbound head')
            if any(x[0]==VAR for x in body) and not a.lower().startswith(('someone ','something ')):raise ValueError('unbound pronoun')
            templates.append((body,head))
        else:
            m=re.fullmatch(r'(?:All )?(.+) (?:people|things) are (.+)',line)
            if m:
                a,b=m.groups()
                body=tuple(parse_atom('something is '+x,True) for x in a.split(', '))
                templates.append((body,parse_atom('something is '+b,True)))
            else:facts.add(parse_atom(line))
    names=set()
    for s,p,_ in list(facts)+list(query)+[x for b,h in templates for x in (*b,h)]:
        if s!=VAR:names.add(s)
        if p[0]!='property':names.add(p[1])
    def bind(x,n):return (n,x[1],x[2]) if x[0]==VAR else x
    rules=[]
    for body,head in templates:
        for n in sorted(names) if any(x[0]==VAR for x in (*body,head)) else (None,):
            rules.append((tuple(bind(x,n) for x in body),bind(head,n)))
    atoms=set(facts)|set(query)|{x for b,h in rules for x in (*b,h)}
    atoms|={(n,p,not neg) for n,p,neg in atoms}
    return tuple(sorted(atoms)),frozenset(facts),tuple(rules),query

# Sparse encoding of the same read/write matrices. Each rule reads a variable
# number of unique atom positions. Group rules by arity for vectorized gathers.
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class SparseWeights:
    groups: tuple
    size: int

    @property
    def nbytes(self):
        return sum(a.nbytes+b.nbytes+c.nbytes for a,b,c in self.groups)

def compile_sparse(atoms,rules,dtype=np.float32):
    index={a:i for i,a in enumerate(atoms)}
    groups={}
    for body,head in rules:
        cols=tuple(sorted({index[a] for a in body}))
        groups.setdefault(len(cols),[]).append((cols,index[head]))
    return SparseWeights(tuple((np.asarray([b for b,_ in rows],dtype=np.int32).reshape(len(rows),n),
                                np.full(len(rows),1-n,dtype=dtype),
                                np.asarray([h for _,h in rows],dtype=np.int32))
                               for n,rows in sorted(groups.items())),len(atoms))

def run_sparse(weights,atoms,facts):
    if weights.size!=len(atoms):raise ValueError('state size')
    dtype=weights.groups[0][1].dtype if weights.groups else np.float32
    state=np.asarray([a in facts for a in atoms],dtype=dtype);trace=[state.copy()]
    for _ in range(len(atoms)+1):
        update=state.copy()
        for inputs,bias,outputs in weights.groups:
            # Unit read/write coefficients are implicit, but indices and bias are stored.
            activation=np.maximum(state[inputs].sum(axis=1)+bias,0)
            np.maximum.at(update,outputs,activation)
        trace.append(update.copy())
        if np.array_equal(update,state):break
        state=update
    return np.array(trace)
