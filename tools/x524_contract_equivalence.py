"""Run frozen X524, no external code or model."""
import datetime
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

from runtime.contract_equivalence import (
    SIZE, compare, digest, literal_masks, receipt, truth_mask, verify,
)


def policies(seed):
    r = random.Random(seed)
    indices = list(range(8))
    r.shuffle(indices)
    signs = [bool(r.randrange(2)) for _ in indices]
    l = [('lit', i, s) for i, s in zip(indices, signs)]
    a, b, c, d = [('or', *l[i:i+2]) for i in range(0, 8, 2)]
    base = ('and', a, b, c, d)
    inv = ('lit', indices[0], not signs[0])
    return indices, signs, [
        base, ('and', d, c, b, a), ('and', b, c, d),
        ('and', base, l[0]), ('and', ('or', inv, l[1]), b, c, d),
        ('and', ('or', a, b), c, d), ('and', base, l[0], inv),
        ('or', l[0], inv),
    ]


def scalar(i, signs, row):
    # Independent reference: no traversal of expression or mask functions.
    v = [bool((row // (2 ** k)) % 2) == s for k, s in zip(i, signs)]
    a, b, c, d = [v[j] or v[j+1] for j in range(0, 8, 2)]
    base = a and b and c and d
    return (
        base, base, b and c and d, base and v[0],
        (not v[0] or v[1]) and b and c and d,
        (a or b) and c and d, False, True,
    )


def run(reverse):
    start = time.perf_counter()
    counts = Counter()
    rows = []
    mask_cpu = scalar_cpu = 0.
    t = time.process_time()
    masks = literal_masks()
    mask_cpu += time.process_time() - t
    for seed in (range(31,-1,-1) if reverse else range(32)):
        i, signs, expr = policies(seed)
        t = time.process_time()
        ref = [scalar(i, signs, row) for row in range(SIZE)]
        columns = list(zip(*ref))
        truth = columns[0]
        expected = [(next((j for j in range(SIZE) if truth[j] and not col[j]), None),
                     next((j for j in range(SIZE) if col[j] and not truth[j]), None))
                    for col in columns]
        scalar_cpu += time.process_time() - t
        t = time.process_time()
        bits = [truth_mask(e,masks) for e in expr]
        diffs = [compare(bits[0], b) for b in bits]
        mask_cpu += time.process_time() - t
        tests = [j for j,b in enumerate(truth) if b][:2] + [j for j,b in enumerate(truth) if not b][:2]
        source = digest({'id':seed,'revision':1,'policy':expr[0]})
        for n in (range(7,-1,-1) if reverse else range(8)):
            m, extra = diffs[n]
            counts['pair_matches'] += diffs[n] == expected[n]
            counts['assignment_matches'] += sum(bool(bits[n] & (1<<j)) == columns[n][j] for j in range(SIZE))
            equal = m is None and extra is None
            counts['equivalent' if equal else 'unequal'] += 1
            if not equal:
                counts['positive_only_misses'] += m is None
                counts['safety_only_misses'] += extra is None
                counts['selected_test_misses'] += all(columns[n][j] == truth[j] for j in tests)
            for witness, direction in ((m,'missing'),(extra,'extra')):
                if witness is not None:
                    counts['witnesses'] += 1
                    counts['valid_witnesses'] += (truth[witness] and not columns[n][witness]) if direction=='missing' else (not truth[witness] and columns[n][witness])
            rec = receipt(seed,1,source,expr[n],bits[n])
            assert verify(rec,seed,1,source,expr[n],masks)
            for field,value in [('revision',2),('source','0'*64),('mask',bits[n]^1)]:
                body = {k:v for k,v in rec.items() if k!='digest'}
                body[field] = value
                mutated = dict(body,digest=digest(body))
                counts['mutants_held'] += not verify(mutated,seed,1,source,expr[n],masks)
            rows.append([seed,n,m,extra,bits[n]])
    counts = dict(counts)
    gates = [counts['pair_matches']==256 and counts['assignment_matches']==65536,
             counts['equivalent']==64 and counts['unequal']==192,
             counts['positive_only_misses']>=32 and counts['safety_only_misses']>=32 and counts['selected_test_misses']>=1,
             counts['witnesses']==counts['valid_witnesses'],
             counts['mutants_held']==768,
             mask_cpu<=scalar_cpu]
    return dict(counts=counts,gates=gates,mask_cpu=mask_cpu,scalar_cpu=scalar_cpu,
                wall=time.perf_counter()-start,digest=digest(sorted(rows)))


def main():
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    replays=[run(False),run(True)]
    assert replays[0]['digest']==replays[1]['digest']
    result=dict(started_at=started,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                replays=replays,gates=[all(r['gates'][i] for r in replays) for i in range(6)])
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
