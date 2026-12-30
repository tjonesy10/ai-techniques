"""Bounded regular-language compiler and disjoint source admission."""
import argparse
from collections import Counter, defaultdict, deque
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import random
import re
from re import _parser as parser, _constants as C
import sys
import time
from tools import x527_regex_split as source

ALPHABET = tuple(range(32, 127))
ALL = frozenset(ALPHABET)


class Unsupported(ValueError):
    pass


class NFA:
    def __init__(self):
        self.edges = []
        self.epsilon = []

    def state(self):
        if len(self.edges) >= 2048:
            raise Unsupported('nfa_cap')
        self.edges.append([])
        self.epsilon.append([])
        return len(self.edges) - 1

    def sequence(self, items):
        start = end = self.state()
        for op, arg in items:
            a, b = self.node(op, arg)
            self.epsilon[end].append(a)
            end = b
        return start, end

    def node(self, op, arg):
        a, b = self.state(), self.state()
        if op in (C.LITERAL, C.NOT_LITERAL, C.ANY, C.IN):
            if op == C.LITERAL:
                chars = {arg}
            elif op == C.NOT_LITERAL:
                chars = ALL - {arg}
            elif op == C.ANY:
                chars = ALL
            else:
                chars, neg = set(), False
                for kind, val in arg:
                    if kind == C.LITERAL:
                        chars.add(val)
                    elif kind == C.RANGE:
                        chars.update(range(val[0], val[1] + 1))
                    elif kind == C.NEGATE:
                        neg = True
                    else:
                        raise Unsupported('class_operation')
                if neg:
                    chars = ALL - chars
            self.edges[a].append((frozenset(chars) & ALL, b))
        elif op == C.SUBPATTERN:
            _, add, remove, inner = arg
            if add or remove:
                raise Unsupported('group_flags')
            x, y = self.sequence(inner)
            self.epsilon[a].append(x)
            self.epsilon[y].append(b)
        elif op == C.BRANCH:
            for branch in arg[1]:
                x, y = self.sequence(branch)
                self.epsilon[a].append(x)
                self.epsilon[y].append(b)
        elif op in (C.MAX_REPEAT, C.MIN_REPEAT):
            lo, hi, inner = arg
            if lo > 20 or hi != C.MAXREPEAT and hi > 20:
                raise Unsupported('repeat_cap')
            end = a
            for _ in range(lo):
                x, y = self.sequence(inner)
                self.epsilon[end].append(x)
                end = y
            self.epsilon[end].append(b)
            if hi == C.MAXREPEAT:
                x, y = self.sequence(inner)
                self.epsilon[end].append(x)
                self.epsilon[y].append(end)
            else:
                for _ in range(hi - lo):
                    x, y = self.sequence(inner)
                    self.epsilon[end].append(x)
                    self.epsilon[y].append(b)
                    end = y
        else:
            raise Unsupported(str(op))
        return a, b

    def determinize(self, start, end):
        def closure(seed):
            found = set(seed)
            todo = list(found)
            while todo:
                for j in self.epsilon[todo.pop()]:
                    if j not in found:
                        found.add(j)
                        todo.append(j)
            return frozenset(found)

        initial = closure([start])
        states, index = [initial], {initial: 0}
        transitions, finals = [], []
        for s in states:
            finals.append(end in s)
            destinations = defaultdict(set)
            for i in s:
                for chars, j in self.edges[i]:
                    for c in chars:
                        destinations[c].add(j)
            row = []
            for c in ALPHABET:
                nxt = closure(destinations[c])
                if nxt not in index:
                    if len(states) >= 256:
                        raise Unsupported('dfa_cap')
                    index[nxt] = len(states)
                    states.append(nxt)
                row.append(index[nxt])
            transitions.append(tuple(row))
        return tuple(finals), tuple(transitions)


def compile_regex(text):
    if not source.eligible(text):
        raise Unsupported('x527_grammar')
    p = parser.parse(text, 0)
    if p.state.flags != re.UNICODE:
        raise Unsupported('flags')
    nfa = NFA()
    start, end = nfa.sequence(p)
    return nfa.determinize(start, end)


def canonical(dfa):
    finals, transitions = dfa
    colors = [int(x) for x in finals]
    while True:
        classes = {}
        new = [classes.setdefault((colors[i], tuple(colors[j] for j in row)), len(classes))
               for i, row in enumerate(transitions)]
        if len(set(new)) == len(set(colors)):
            colors = new
            break
        colors = new
    reps = {color: i for i, color in enumerate(colors)}
    order = [colors[0]]
    index = {colors[0]: 0}
    rows = []
    for color in order:
        i = reps[color]
        row = []
        for j in transitions[i]:
            c = colors[j]
            if c not in index:
                index[c] = len(order)
                order.append(c)
            row.append(index[c])
        rows.append((finals[i], tuple(row)))
    return tuple(rows)


def accepts(dfa, text):
    s = 0
    for c in text:
        if ord(c) not in ALL:
            raise ValueError('outside alphabet')
        s = dfa[1][s][ord(c) - 32]
    return dfa[0][s]


def witness(a, b=None, desired=True):
    """Independent product traversal of unminimized DFAs; None means no witness."""
    initial = (0, 0) if b is not None else (0,)
    parents = {initial: None}
    queue = deque([initial])
    while queue:
        s = queue.popleft()
        found = a[0][s[0]] != b[0][s[1]] if b is not None else a[0][s[0]] == desired
        if found:
            chars = []
            while parents[s] is not None:
                s, c = parents[s]
                chars.append(chr(c))
            return ''.join(reversed(chars))
        for i, c in enumerate(ALPHABET):
            z = ((a[1][s[0]][i], b[1][s[1]][i]) if b is not None
                 else (a[1][s[0]][i],))
            if z not in parents:
                if len(parents) >= 65536:
                    raise Unsupported('product_cap')
                parents[z] = s, c
                queue.append(z)
    return None


def signature(dfa):
    return sha256(json.dumps(canonical(dfa), separators=(',', ':')).encode()).hexdigest()


def check_python(target, dfa):
    ref = re.compile(target)
    rng = random.Random(int.from_bytes(sha256(target.encode()).digest(), 'big'))
    words = ['', *(chr(c) for c in ALPHABET)]
    for want in (True, False):
        w = witness(dfa, desired=want)
        if w is not None and len(w) <= 12:
            words.append(w)
    words.extend(''.join(chr(rng.choice(ALPHABET)) for _ in range(rng.randrange(9)))
                 for _ in range(8))
    return len(words), sum(accepts(dfa, w) != bool(ref.fullmatch(w)) for w in words)


def audit(data, reverse=False):
    start, cpu = time.perf_counter(), time.process_time()
    targets = sorted({r[2] for r in data if source.eligible(r[2])}, reverse=reverse)
    automata, sigs, rejected = {}, {}, {}
    checks = mismatches = 0
    groups = defaultdict(list)
    for target in targets:
        try:
            dfa = compile_regex(target)
        except Unsupported as e:
            rejected[target] = str(e)
            continue
        sig = signature(dfa)
        automata[target], sigs[target] = dfa, sig
        groups[sig].append(target)
        n, m = check_python(target, dfa)
        checks += n
        mismatches += m
    equiv = equiv_fail = distinct = distinct_fail = reference_fail = 0
    previous = None
    for sig in sorted(groups):
        members = sorted(groups[sig])
        first = members[0]
        a = automata[first]
        for t in members[1:]:
            equiv += 1
            equiv_fail += witness(a, automata[t]) is not None
        if previous is not None:
            other = automata[previous]
            w = witness(a, other)
            distinct += 1
            if w is None or accepts(a, w) == accepts(other, w):
                distinct_fail += 1
            elif len(w) <= 12:
                reference_fail += (bool(re.fullmatch(first, w)) != accepts(a, w)
                                   or bool(re.fullmatch(previous, w)) != accepts(other, w))
        previous = first
    exact = source.grouped(data, range(len(data)))
    parent = exact.copy()
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    seen = {}
    admitted = [r[2] in sigs for r in data]
    for i in range(len(data)):
        if admitted[i]:
            sig = sigs[data[i][2]]
            j = seen.setdefault(sig, i)
            a, b = root(i), root(j)
            parent[max(a,b)] = min(a,b)
    semantic = [root(i) for i in range(len(data))]
    def stats(split):
        s = [source.held(x) for x in split]
        result = source.check_partition([x for x in s for _ in range(2)], data, admitted)
        dev = {sigs[r[2]] for i, r in enumerate(data) if admitted[i] and not s[i]}
        held = {sigs[r[2]] for i, r in enumerate(data) if admitted[i] and s[i]}
        result['semantic_overlap'] = len(dev & held)
        result['held_pairs_with_dev_language'] = sum(admitted[i] and s[i] and sigs[r[2]] in dev for i,r in enumerate(data))
        result['dev_languages'], result['held_languages'] = len(dev), len(held)
        return result
    old, new = stats(exact), stats(semantic)
    prompts = defaultdict(set)
    for i, r in enumerate(data):
        if admitted[i]:
            for v in (0,1):
                prompts[source.key(r[v])].add(sigs[r[2]])
    controls = [witness(compile_regex('a|b'), compile_regex('[ab]')) is None,
                witness(compile_regex('a*'), compile_regex('a+')) == '',
                witness(compile_regex('a{2}'), compile_regex('a{3}')) == 'aa']
    for target in ('a*+', r'(a)\1'):
        try:
            compile_regex(target)
        except Unsupported:
            controls.append(True)
        else:
            controls.append(False)
    # Mutate one admitted row whose semantic language has another admitted row.
    counts = Counter(sigs[r[2]] for i,r in enumerate(data) if admitted[i])
    i = next((i for i,r in enumerate(data) if admitted[i] and counts[sigs[r[2]]] > 1), None)
    if i is None:
        controls.append(False)
    else:
        mutant = [source.held(x) for x in semantic]
        mutant[i] = not mutant[i]
        dev = {sigs[r[2]] for j,r in enumerate(data) if admitted[j] and not mutant[j]}
        held = {sigs[r[2]] for j,r in enumerate(data) if admitted[j] and mutant[j]}
        controls.append(bool(dev & held))
    digest = sha256(json.dumps([semantic, sorted(sigs.items()), sorted(rejected.items())],
                               separators=(',', ':')).encode()).hexdigest()
    eligible = sum(source.eligible(r[2]) for r in data)
    return {'eligible_pairs': eligible, 'admitted_pairs': sum(admitted),
            'eligible_unique_targets': len(targets), 'admitted_unique_targets': len(sigs),
            'rejected_unique_by_reason': dict(Counter(rejected.values())),
            'language_classes': len(groups), 'largest_language_class': max(map(len,groups.values())),
            'python_checks': checks, 'python_mismatches': mismatches,
            'equiv_pairs': equiv, 'equiv_fail': equiv_fail, 'distinct_pairs': distinct,
            'distinct_fail': distinct_fail, 'witness_reference_fail': reference_fail,
            'max_dfa_states': max(len(d[0]) for d in automata.values()),
            'ambiguous_text_keys': sum(len(v)>1 for v in prompts.values()),
            'normalized_text_keys': len(prompts), 'old_split': old, 'new_split': new,
            'controls': controls, 'digest': digest,
            'gates': [sum(admitted) >= .9*eligible, not (mismatches or equiv_fail),
                      not (distinct_fail or reference_fail),
                      source.safe(new) and new['semantic_overlap']==0
                      and new['held_pairs']>=100 and new['dev_pairs']>=.6*sum(admitted),
                      all(controls)],
            'cpu_s': time.process_time()-cpu, 'wall_s': time.perf_counter()-start}


def main():
    arg = argparse.ArgumentParser()
    arg.add_argument('source', type=Path)
    arg.add_argument('output', type=Path)
    args = arg.parse_args()
    started = datetime.now(timezone.utc).isoformat()
    data = source.read_source(args.source / 'datasets')
    a,b = audit(data), audit(data, True)
    comparable = lambda x: {k:v for k,v in x.items() if k not in ('cpu_s','wall_s')}
    gates = a['gates'] + [comparable(a)==comparable(b)]
    result = {'started_at':started,'completed_at':datetime.now(timezone.utc).isoformat(),
              'runtime':sys.version,'gates':gates,'replays':[a,b]}
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
