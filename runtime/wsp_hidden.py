"""Finite, resettable Moore-machine identification from observable bits.

No promise outside a declared hypothesis family and truthful membership oracle.
"""
from dataclasses import dataclass
from itertools import product
from collections import deque
import numpy as np

@dataclass(frozen=True)
class Machine:
    table: tuple[tuple[int, int], ...]
    outputs: tuple[int, ...]

    def __post_init__(self):
        n = len(self.table)
        if not 1 <= n <= 7 or len(self.outputs) != n:
            raise ValueError("state count")
        if any(len(row) != 2 or any(type(x) is not int or not 0 <= x < n for x in row) for row in self.table):
            raise ValueError("transition")
        if any(type(x) is not int or x not in (0, 1) for x in self.outputs):
            raise ValueError("output")

    def trace(self, word):
        state = 0
        out = [self.outputs[state]]
        for x in word:
            if type(x) is not int or x not in (0, 1):
                raise ValueError("symbol")
            state = self.table[state][x]
            out.append(self.outputs[state])
        return tuple(out)

def words(max_length):
    return tuple(w for k in range(max_length+1) for w in product((0,1),repeat=k))

def enumerate_three():
    for cells in product(range(3), repeat=6):
        table = tuple((cells[i], cells[i+1]) for i in (0,2,4))
        for out in product((0,1),repeat=3):
            yield Machine(table,out)

def distinguishing_word(a, b):
    """Complete product search from the initial state; returns None iff equivalent."""
    todo = deque([(0,0,())])
    seen = {(0,0)}
    while todo:
        x,y,w = todo.popleft()
        if a.outputs[x] != b.outputs[y]:
            return w
        for s in (0,1):
            pair = (a.table[x][s],b.table[y][s])
            if pair not in seen:
                seen.add(pair)
                todo.append((*pair,w+(s,)))
    return None

@dataclass(frozen=True)
class Bank:
    machines: tuple[Machine,...]
    queries: tuple[tuple[int,...],...]
    predictions: np.ndarray
    total: int

    @classmethod
    def build(cls):
        universe = words(5)
        reps = {}
        count = 0
        for m in enumerate_three():
            sig = tuple(m.trace(w)[-1] for w in universe)
            if sig in reps:
                if distinguishing_word(m,reps[sig]) is not None:
                    raise ValueError("query universe fails to separate behaviors")
            else:
                reps[sig] = m
            count += 1
        pred=np.array(list(reps),dtype=np.uint8)
        pred.setflags(write=False)
        return cls(tuple(reps.values()), universe, pred, count)

    def initial(self):
        return np.arange(len(self.machines))

    def filter(self, ids, query, observed):
        if type(query) is not int or not 0 <= query < len(self.queries) or type(observed) is not int or observed not in (0,1):
            raise ValueError("invalid query receipt")
        return ids[self.predictions[ids,query] == observed]

    def active(self, ids, used):
        if len(ids) <= 1:
            return None
        ones = self.predictions[ids].sum(axis=0)
        split = np.minimum(ones,len(ids)-ones)
        for q in used:
            split[q]=0
        # Shortlex query index breaks ties, and no pointless queries.
        best = int(np.argmax(split))
        return best if split[best] else None

    def consensus(self, ids, word):
        """Return only the unanimous *prefix* of the observable output trace."""
        if not len(ids):
            return ()
        traces = np.array([self.machines[i].trace(word) for i in ids],dtype=np.uint8)
        unanimous=np.all(traces==traces[0],axis=0)
        count=int(np.argmin(unanimous)) if not unanimous.all() else len(word)+1
        return tuple(int(v) for v in traces[0,:count])
