"""Shared recurrent attention/gated tensor specialist for typed frame commands.

The stream supplies opcode and raw literal slots only. Parent/subject inheritance,
stack addressing, and edge construction occur inside the recurrent block.
"""
from dataclasses import dataclass
import numpy as np

# open explicit, open inherited, theme, recipient, close, no-op
PUSH, INHERIT, THEME, RECIPIENT, POP, PAD = range(6)
ARITY = 6

@dataclass(frozen=True)
class Weights:
    up: np.ndarray
    down: np.ndarray
    keys: np.ndarray
    roles: np.ndarray
    selectors: np.ndarray
    anchors: int
    predicates: int

def compile_stack(capacity, anchors, predicates, dtype):
    if min(capacity, anchors, predicates) < 1:
        raise ValueError("positive bounds required")
    eye = np.eye(capacity+1, dtype=dtype)
    up = np.roll(eye, 1, axis=1)
    up[-1] = 0
    down = np.roll(eye, -1, axis=1)
    down[0] = 0
    roles = np.zeros((ARITY, 2), dtype=dtype)
    roles[THEME,0] = roles[RECIPIENT,1] = 1
    # explicit, inherit, bind, pop, stay
    selectors = np.zeros((ARITY,5), dtype=dtype)
    for op, col in enumerate((0,1,2,2,3,4)):
        selectors[op,col] = 1
    return Weights(up,down,eye*16,roles,selectors,anchors,predicates)

def encode(commands, w):
    # No inherited values, parent IDs, or resolved binding outputs in this adapter.
    dtype = w.up.dtype
    eye_a = np.eye(w.anchors+1, dtype=dtype)
    eye_p = np.eye(w.predicates+1, dtype=dtype)
    c = np.asarray(commands, dtype=int)
    op = np.eye(ARITY,dtype=dtype)[c[...,0]]
    # zero means absent, encoded as all zeros rather than an extra symbol.
    return op, eye_a[c[...,1]][...,1:], eye_p[c[...,2]][...,1:], eye_a[c[...,3]][...,1:]

def initial(batch, w):
    d = np.zeros((batch,len(w.up)),dtype=w.up.dtype)
    d[:,0] = 1
    return d, np.zeros((batch,len(w.up),2,w.anchors),dtype=w.up.dtype)

def gate(x,g):
    return np.maximum(x+g-1,0)

def step(w, state, token):
    d, stack = state
    op,event,pred,arg = token
    e,i,b,p,n = (op@w.selectors).T
    push = e+i
    stay = b+n
    # Shared attention reads the dynamically selected stack address.
    logits = d@w.keys.T
    prob = np.exp(logits-logits.max(axis=1,keepdims=True))
    prob /= prob.sum(axis=1,keepdims=True)
    read = np.einsum("bd,bdka->bka",prob,stack)
    read = np.clip(2*read-0.5,0,1)
    parent,prev_subject = read[:,0],read[:,1]
    subj = gate(arg,e[:,None])+gate(prev_subject,i[:,None])
    new_depth = gate(d@w.up,push[:,None])+gate(d@w.down,p[:,None])+gate(d,stay[:,None])
    write = gate(new_depth,push[:,None])
    clear = gate(d,p[:,None])+write
    value = np.stack((gate(event,push[:,None]),subj),axis=1)
    next_stack = gate(stack,1-clear[:,:,None,None])+gate(value[:,None,:,:],write[:,:,None,None])
    # Emit typed edges, not textual predictions. Parent->child comes from stack.
    emitted = (gate(event,push[:,None])+gate(parent,b[:,None]),
               gate(pred,push[:,None]),subj,gate(parent,push[:,None]),
               gate(arg,b[:,None]),op@w.roles)
    return (new_depth,next_stack),emitted

def admissible(commands, capacity, anchors, predicates):
    """Structural admission only; does not compute parent or inherited subject."""
    frames = []
    seen = set()
    roots = 0
    for row in commands:
        if len(row)!=4 or any(type(v) is not int for v in row):
            return False
        op,event,pred,arg = row
        if op in (PUSH,INHERIT):
            if (not 1<=event<=anchors or event in seen or not 1<=pred<=predicates
                or len(frames)>=capacity or (op==INHERIT and (not frames or arg!=0))
                or (op==PUSH and not 1<=arg<=anchors)):
                return False
            roots += not frames
            seen.add(event)
            frames.append(set())
        elif op in (THEME,RECIPIENT):
            if event or pred or not 1<=arg<=anchors or not frames or op in frames[-1]:
                return False
            frames[-1].add(op)
        elif op==POP:
            if event or pred or arg or not frames:
                return False
            frames.pop()
        else:
            return False
    return roots==1 and not frames
