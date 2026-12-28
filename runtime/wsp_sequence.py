"""Compile finite state tables into a shared numerical attention/MLP block."""
from dataclasses import dataclass
import hashlib
import json
import numpy as np


@dataclass(frozen=True)
class Program:
    table: tuple[tuple[int, ...], ...]
    initial: int
    capacity: int

    def __post_init__(self):
        if type(self.table) is not tuple or not 2 <= len(self.table) <= 8:
            raise ValueError("state count")
        s = len(self.table)
        if type(self.table[0]) is not tuple:
            raise ValueError("row type")
        a = len(self.table[0])
        if not 2 <= a <= 6:
            raise ValueError("alphabet count")
        if any(type(row) is not tuple or len(row) != a or
               any(type(v) is not int or not 0 <= v < s for v in row)
               for row in self.table):
            raise ValueError("transition")
        if type(self.initial) is not int or not 0 <= self.initial < s:
            raise ValueError("initial")
        if type(self.capacity) is not int or not 1 <= self.capacity <= 64:
            raise ValueError("capacity")


@dataclass(frozen=True)
class Weights:
    q: np.ndarray
    k: np.ndarray
    v: np.ndarray
    first: np.ndarray
    bias: np.ndarray
    second: np.ndarray
    states: int
    alphabet: int
    positions: int

    def tensors(self):
        return self.q, self.k, self.v, self.first, self.bias, self.second

    def digest(self):
        h = hashlib.sha256()
        h.update(json.dumps([self.states, self.alphabet, self.positions]).encode())
        for a in self.tensors():
            h.update(str(a.dtype).encode())
            h.update(str(a.shape).encode())
            h.update(a.tobytes())
        return h.hexdigest()


def compile_program(program: Program, dtype=np.float64) -> Weights:
    if np.dtype(dtype) not in (np.dtype("float64"), np.dtype("float32"), np.dtype("float16")):
        raise ValueError("dtype")
    s, a, p = len(program.table), len(program.table[0])+1, program.capacity+1
    c = s+p+1
    z = lambda shape: np.zeros(shape, dtype=dtype)
    q, k, v = z((c,p)), z((p+a,p)), z((p+a,a))
    q[s:s+p,:] = 12*np.eye(p,dtype=dtype)
    k[:p,:] = np.eye(p,dtype=dtype)
    v[p:,:] = np.eye(a,dtype=dtype)
    # State-symbol conjunctions, position/terminal conjunctions, halt readout.
    n = s*a+2*p+1
    first, bias, second = z((c+a,n)), z(n), z((n,c))
    for st in range(s):
        for symbol in range(a):
            i = st*a+symbol
            first[st,i] = first[c+symbol,i] = 1
            bias[i] = -1
            second[i, st if symbol == a-1 else program.table[st][symbol]] = 1
    for pos in range(p):
        for eos in (0,1):
            i = s*a+2*pos+eos
            first[s+pos,i] = 1
            first[c+a-1,i] = 1 if eos else -1
            bias[i] = -1 if eos else 0
            second[i,s+(pos if eos else min(pos+1,p-1))] = 1
    first[c+a-1,-1] = second[-1,-1] = 1
    return Weights(q,k,v,first,bias,second,s,a,p)


def encode(weights, initial, symbols):
    s,a,p = weights.states,weights.alphabet,weights.positions
    if type(initial) is not int or not 0 <= initial < s:
        raise ValueError("initial")
    if type(symbols) is not tuple or len(symbols) >= p or any(
        type(x) is not int or not 0 <= x < a-1 for x in symbols
    ):
        raise ValueError("sequence")
    bank = np.zeros((p,p+a),dtype=weights.q.dtype)
    bank[:,:p] = np.eye(p,dtype=weights.q.dtype)
    bank[np.arange(p),p+np.array(symbols+(a-1,)*(p-len(symbols)), dtype=int)] = 1
    controller = np.zeros(s+p+1,dtype=weights.q.dtype)
    controller[initial] = controller[s] = 1
    return controller, bank


def step(weights, controller, keys, values):
    scores = (controller @ weights.q) @ keys.T
    probability = np.exp(scores-scores.max())
    probability /= probability.sum()
    read = probability @ values
    # Saturated ramp restores one-hot symbols without discrete argmax in the loop.
    symbol = 2*np.maximum(read-.25,0)-2*np.maximum(read-.75,0)
    updated = np.maximum(np.concatenate((controller,symbol)) @ weights.first + weights.bias,0) @ weights.second
    margin = float(np.sort(read)[-1]-np.sort(read)[-2])
    return updated, margin


def rollout(weights, initial, symbols, loops):
    if type(loops) is not int or not 0 <= loops <= 2*weights.positions:
        raise ValueError("loop budget")
    controller, bank = encode(weights,initial,symbols)
    keys, values = bank@weights.k, bank@weights.v
    trace, margins = [controller.copy()], []
    for _ in range(loops):
        controller, margin = step(weights,controller,keys,values)
        trace.append(controller.copy())
        margins.append(margin)
    return np.asarray(trace), margins
