"""Version-bound, narrowly typed updates for compiled sequence specialists.

This is an in-memory pure transformation, not a concurrent publication service.
The caller owns the current snapshot and decides whether a proposal is authorized.
"""
from dataclasses import dataclass, replace
import hashlib
import json
import numpy as np
from runtime.wsp_sequence import Program, Weights, compile_program


@dataclass(frozen=True)
class Snapshot:
    program: Program
    weights: Weights
    revision: int

    def identity(self):
        data = [self.revision, self.program.table, self.program.initial,
                self.program.capacity, self.weights.digest()]
        return hashlib.sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class Edit:
    state: int
    symbol: int
    old: int
    new: int


@dataclass(frozen=True)
class Patch:
    base: str
    edits: tuple[Edit, ...]


def immutable(a):
    return np.frombuffer(a.tobytes(), dtype=a.dtype).reshape(a.shape)


def snapshot(program, dtype=np.float64):
    w = compile_program(program, dtype)
    return Snapshot(program, replace(w, **{name: immutable(getattr(w, name)) for name in
                    ("q", "k", "v", "first", "bias", "second")}), 0)


def checked_source(current, patch):
    if type(current.revision) is not int or current.revision < 0:
        raise ValueError("revision")
    canonical = compile_program(current.program, current.weights.q.dtype)
    if current.weights.digest() != canonical.digest():
        raise ValueError("base weights differ from source")
    if type(patch) is not Patch or patch.base != current.identity():
        raise ValueError("stale patch")
    if type(patch.edits) is not tuple or not patch.edits:
        raise ValueError("empty or malformed edits")
    s, a = len(current.program.table), len(current.program.table[0])
    if len(patch.edits) > s*a:
        raise ValueError("edit count")
    table = [list(r) for r in current.program.table]
    seen = set()
    for e in patch.edits:
        if type(e) is not Edit or any(type(x) is not int for x in
                                     (e.state, e.symbol, e.old, e.new)):
            raise ValueError("edit type")
        if not (0 <= e.state < s and 0 <= e.symbol < a and
                0 <= e.old < s and 0 <= e.new < s):
            raise ValueError("edit bounds")
        if (e.state, e.symbol) in seen or table[e.state][e.symbol] != e.old or e.old == e.new:
            raise ValueError("duplicate, stale transition or no-op")
        seen.add((e.state, e.symbol))
        table[e.state][e.symbol] = e.new
    return Program(tuple(tuple(row) for row in table), current.program.initial,
                   current.program.capacity)


def sparse_candidate(current, patch):
    new = current.weights.second.copy()
    for e in patch.edits:
        row = e.state * current.weights.alphabet + e.symbol
        new[row, e.old], new[row, e.new] = 0, 1
    return replace(current.weights, second=new)


def apply(current, patch, candidate=None):
    """Validate source, patch and candidate against a whole fresh compilation.

    Passing an external candidate cannot bypass the declared row update.
    Return independent immutable storage (even if input arrays were mutable).
    """
    target = checked_source(current, patch)
    weights = sparse_candidate(current, patch) if candidate is None else candidate
    expected = compile_program(target, current.weights.q.dtype)
    if type(weights) is not Weights or weights.digest() != expected.digest():
        raise ValueError("candidate differs from declared source")
    # Freeze trusted fresh bytes, not mutable untrusted candidate buffers.
    frozen = replace(expected, **{name: immutable(getattr(expected, name)) for name in
                     ("q", "k", "v", "first", "bias", "second")})
    return Snapshot(target, frozen, current.revision+1)
