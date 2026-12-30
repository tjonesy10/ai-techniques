"""Audit paired NL-RX source partitions without executing upstream code."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
import unicodedata

PINS = {
    'NL-RX-Turk/src.txt': 'c4abd0cf27ad44fabb8a1c198bc5698fae2424287d4b054b31f670f4c33dc81c',
    'NL-RX-Turk/targ.txt': 'cf7c6126d2e1cbd4fbc171421dad1e7f2860f93f9153ea0eb24555d6ed5e8b67',
    'NL-RX-Synth/src.txt': 'df4cbf92812314bd98eabfd40ab345d262bce84decfb9b723a40efb541d82bf4',
    'NL-RX-Synth/targ.txt': 'cf7c6126d2e1cbd4fbc171421dad1e7f2860f93f9153ea0eb24555d6ed5e8b67',
    'license.md': '5fc8ed368e857217a497a1d44e745dd736fd96d5bf2dec71acdd71b8da1f1c17',
}


def verified(data, expected):
    if sha256(data).hexdigest() != expected:
        raise ValueError("source digest mismatch")
    return data


def rows(turk, synth, gold_a, gold_b):
    if not (len(turk) == len(synth) == len(gold_a) == len(gold_b)) or gold_a != gold_b:
        raise ValueError("pair alignment mismatch")
    if not turk or any(not x.strip() for x in turk + synth + gold_a):
        raise ValueError("empty source row")
    return list(zip(turk, synth, gold_a))


def read_source(path):
    source = {name: verified((path / name).read_bytes(), h) for name, h in PINS.items()}
    return rows(*[source[key].decode('utf-8').splitlines() for key in (
        'NL-RX-Turk/src.txt', 'NL-RX-Synth/src.txt', 'NL-RX-Turk/targ.txt', 'NL-RX-Synth/targ.txt')])


def key(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def keys(row):
    return {('n', key(row[0])), ('n', key(row[1])), ('r', row[2])}


def eligible(target):
    if len(target) > 160 or not re.fullmatch(r'[A-Za-z0-9.*+?()\[\]{},|\- ]+', target):
        return False
    if any(int(n) > 20 for b in re.findall(r'\{([^{}]*)\}', target)
           for n in re.findall(r'[0-9]+', b)):
        return False
    try:
        re.compile(target)
    except re.error:
        return False
    return True


def grouped(data, order):
    parent = list(range(len(data)))
    def root(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    seen = {}
    for i in order:
        for k in keys(data[i]):
            j = seen.setdefault(k, i)
            a, b = root(i), root(j)
            parent[max(a, b)] = min(a, b)
    return [root(i) for i in range(len(data))]


def independently_grouped(data, order):
    order = tuple(order)
    # Inverted edge lists + explicit graph traversal, no union-find.
    groups = defaultdict(list)
    for i in order:
        a, b, t = data[i]
        for k in (('n', key(a)), ('n', key(b)), ('r', t)):
            groups[k].append(i)
    unseen = set(range(len(data)))
    visited_keys = set()
    labels = [-1] * len(data)
    for i in order:
        if i not in unseen:
            continue
        queue, members = [i], []
        unseen.remove(i)
        while queue:
            j = queue.pop()
            members.append(j)
            a, b, t = data[j]
            for k in (('n', key(a)), ('n', key(b)), ('r', t)):
                if k not in visited_keys:
                    visited_keys.add(k)
                    for neighbor in groups[k]:
                        if neighbor in unseen:
                            unseen.remove(neighbor)
                            queue.append(neighbor)
        for j in members:
            labels[j] = min(members)
    return labels


def held(key_value):
    return int.from_bytes(sha256(str(key_value).encode()).digest()[:8], 'big') % 5 == 0


def check_partition(split, data, allowed=None):
    records = [(i, v, key(row[v]), row[2], split[2*i+v])
               for i, row in enumerate(data) for v in range(2)
               if allowed is None or allowed[i]]
    dev = [r for r in records if not r[-1]]
    test = [r for r in records if r[-1]]
    a = [{r[col] for r in dev} for col in (0, 2, 3)]
    b = [{r[col] for r in test} for col in (0, 2, 3)]
    return {'dev_records': len(dev), 'held_records': len(test),
            'dev_pairs': len(a[0]), 'held_pairs': len(b[0]),
            'pair_overlap': len(a[0] & b[0]),
            'normalized_prompt_overlap_keys': len(a[1] & b[1]),
            'exact_target_overlap_keys': len(a[2] & b[2]),
            'held_records_with_dev_pair': sum(r[0] in a[0] for r in test),
            'held_records_with_dev_prompt': sum(r[2] in a[1] for r in test),
            'held_records_with_dev_target': sum(r[3] in a[2] for r in test)}


def safe(m):
    return not any(m[k] for k in ('pair_overlap', 'normalized_prompt_overlap_keys',
                                  'exact_target_overlap_keys'))


def audit(data, reverse=False):
    start_wall, start_cpu = time.perf_counter(), time.process_time()
    order = list(range(len(data)))
    if reverse:
        order.reverse()
    groups = grouped(data, order)
    other = independently_grouped(data, list(reversed(order)))
    sizes = Counter(groups)
    allowed = [eligible(row[2]) for row in data]
    splits = {
        'variant_row': [held(f'{v}:{i}') for i in range(len(data)) for v in range(2)],
        'paired_row': [held(i) for i in range(len(data)) for _ in range(2)],
        'connected': [held(groups[i]) for i in range(len(data)) for _ in range(2)],
    }
    metrics = {name: {'all': check_partition(split, data),
                      'eligible': check_partition(split, data, allowed)}
               for name, split in splits.items()}
    collisions = {}
    for name, variants in [('turk', [0]), ('synth', [1]), ('both', [0, 1])]:
        labels = defaultdict(set)
        for i in order:
            for v in variants:
                labels[key(data[i][v])].add(data[i][2])
        collisions[name] = {'prompt_keys': len(labels),
                            'multi_target_keys': sum(len(v) > 1 for v in labels.values()),
                            'max_targets': max((len(v) for v in labels.values()), default=0)}
    errors = []
    for action in (lambda: verified(b'changed', PINS['NL-RX-Turk/src.txt']),
                   lambda: rows(['a'], ['b'], ['x'], ['y'])):
        try:
            action()
        except ValueError:
            errors.append(True)
        else:
            errors.append(False)
    mutant = splits['connected'].copy()
    mutant[0] = not mutant[0]
    errors.append(not safe(check_partition(mutant, data)))
    m = metrics['connected']
    digest = sha256(json.dumps({'groups': groups, 'splits': splits}, sort_keys=True).encode()).hexdigest()
    return {
        'n_pairs': len(data), 'n_unique_targets': len({r[2] for r in data}),
        'eligible_pairs': sum(allowed), 'components': len(sizes),
        'component_size_histogram': dict(sorted(Counter(sizes.values()).items())),
        'largest_components': sorted(sizes.values(), reverse=True)[:10],
        'exact_memberships': sum(a == b for a, b in zip(groups, other)),
        'collisions': collisions, 'metrics': metrics, 'integrity_controls': errors,
        'digest': digest, 'gates': [len(data) > 0, groups == other and m['all']['pair_overlap'] == 0,
                                   safe(m['all']), m['eligible']['held_pairs'] >= 100
                                   and m['all']['dev_pairs'] >= .6 * len(data), all(errors)],
        'cpu_s': time.process_time() - start_cpu, 'wall_s': time.perf_counter() - start_wall,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    started = datetime.now(timezone.utc).isoformat()
    data = read_source(args.source / 'datasets')
    a, b = audit(data), audit(data, reverse=True)
    comparable = lambda x: {k: v for k, v in x.items() if k not in ('cpu_s', 'wall_s')}
    gates = a['gates'] + [comparable(a) == comparable(b)]
    args.output.write_text(json.dumps({'started_at': started,
        'completed_at': datetime.now(timezone.utc).isoformat(), 'gates': gates,
        'replays': [a, b]}, indent=2) + '\n')
    print(json.dumps({'gates': gates, 'first': a}, indent=2))


if __name__ == '__main__':
    main()
