"""Bounded local scheduling only: no authority, retries, or effect admission."""
from enum import Enum


class Stage(Enum):
    PROVISION = 'provision'
    ADMIT = 'admit'
    RESERVE = 'reserve'
    COMMIT = 'commit'
    OBSERVE = 'observe'
    SETTLE = 'settle'


ORDER = tuple(Stage)
OK = 'ok'
EDGES = tuple((stage, OK, nxt) for stage, nxt in zip(ORDER, (*ORDER[1:], None)))


def direct(handlers):
    trace = []
    for stage in ORDER:
        trace.append(stage.value)
        if handlers[stage]() != OK:
            return 'hold', trace
    return 'settled', trace


def compile_edges(edges):
    table = {}
    for stage, action, nxt in edges:
        if stage not in ORDER or action != OK or (nxt is not None and nxt not in ORDER):
            return None
        if stage in table:
            return None
        table[stage] = nxt
    # This workload requires all obligations in their fixed order. Reject topology
    # before callbacks, including early termination, disconnected nodes and loops.
    cursor = ORDER[0]
    for expected in ORDER:
        if cursor != expected or cursor not in table:
            return None
        cursor = table[cursor]
    if cursor is not None:
        return None
    return table


def graph(handlers, edges=EDGES):
    table = compile_edges(edges)
    if table is None:
        return 'hold', []
    trace = []
    cursor = ORDER[0]
    for _ in ORDER:
        trace.append(cursor.value)
        if handlers[cursor]() != OK:
            return 'hold', trace
        cursor = table[cursor]
        if cursor is None:
            return 'settled', trace
    return 'hold', trace
