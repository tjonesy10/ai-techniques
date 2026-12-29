"""Bounded evidence-to-program adapter. Authority is supplied by caller."""
from collections import Counter
from dataclasses import dataclass
from runtime.wsp_sequence import Program


@dataclass(frozen=True)
class Evidence:
    states: int
    alphabet: int
    observations: tuple[tuple[int, int, int], ...]
    confirmations: tuple[tuple[int, int, int], ...] = ()

    def __post_init__(self):
        if type(self.states) is not int or not 2 <= self.states <= 7:
            raise ValueError("state count (reserve one unknown state)")
        if type(self.alphabet) is not int or not 2 <= self.alphabet <= 6:
            raise ValueError("alphabet")
        for rows in (self.observations, self.confirmations):
            if type(rows) is not tuple:
                raise ValueError("immutable rows")
            for row in rows:
                if (type(row) is not tuple or len(row) != 3
                        or any(type(v) is not int for v in row)
                        or not (0 <= row[0] < self.states and 0 <= row[1] < self.alphabet
                                and 0 <= row[2] < self.states)):
                    raise ValueError("invalid observation")
        cells = [r[:2] for r in self.confirmations]
        if len(set(cells)) != len(cells):
            raise ValueError("duplicate confirmation")
        raw = Evidence(self.states, self.alphabet, self.observations) if cells else None
        if raw and any(cell not in raw.unresolved() for cell in cells):
            raise ValueError("confirmation must resolve unknown cell")

    def table(self):
        seen = {}
        for s, a, t in self.observations:
            seen.setdefault((s, a), set()).add(t)
        confirmed = {(s, a): t for s, a, t in self.confirmations}
        return tuple(tuple(
            confirmed.get((s, a), next(iter(seen[(s, a)]))
                          if len(seen.get((s, a), ())) == 1 else self.states)
            for a in range(self.alphabet)) for s in range(self.states))

    def unresolved(self):
        return tuple((s, a) for s, row in enumerate(self.table())
                     for a, t in enumerate(row) if t == self.states)

    def confirm(self, cell, value):
        if cell not in self.unresolved():
            raise ValueError("cell is not unresolved")
        return Evidence(self.states, self.alphabet, self.observations,
                        self.confirmations + (tuple(cell) + (value,),))

    def program(self, capacity=32):
        return Program(self.table() + ((self.states,) * self.alphabet,), 0, capacity)


def first_blocked(table, sequence):
    state = 0
    for symbol in sequence:
        nxt = table[state][symbol]
        if nxt == len(table):
            return state, symbol
        state = nxt
    return None


def probe_active(evidence, development):
    table = evidence.table()
    counts = Counter(cell for seq in development
                     if (cell := first_blocked(table, seq)) is not None)
    return min(evidence.unresolved(), key=lambda c: (-counts[c], c))
