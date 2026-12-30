"""X510: conditional report cache with current-source exact dependency checks."""
import hashlib
import json
import random
import time
import resource
from pathlib import Path

SEEDS = tuple(range(510001, 510065))
LINES = 16
STAGES = 12
FIELDS = ('selector', 'domestic_quantity', 'domestic_price', 'domestic_deduction',
          'export_quantity', 'export_price', 'export_deduction')
AST = ('choose', ('read','selector'),
       ('sub', ('mul', ('read','domestic_quantity'), ('read','domestic_price')), ('read','domestic_deduction')),
       ('sub', ('mul', ('read','export_quantity'), ('read','export_price')), ('read','export_deduction')))
CONTRACT = hashlib.sha256(json.dumps(AST, separators=(',', ':')).encode()).hexdigest()
ARMS = ('full', 'static', 'active', 'value_only')


def history(seed):
    rng = random.Random(seed)
    rows = []
    for _ in range(LINES):
        q, p, d = rng.randint(1,500),rng.randint(10,50),rng.randint(0,9)
        rows.append(dict(zip(FIELDS, [(0,1,True),(q,1,True),(p,1,True),(d,1,True),
                                       (q,1,True),(p,1,True),(d,1,True)])))
    for stage in range(STAGES):
        if stage:
            rows = [dict(row) for row in rows]
            for i,row in enumerate(rows):
                def setfield(k, v=None, access=True):
                    old = row[k]
                    row[k] = (old[0] if v is None else v, old[1]+1, access)
                if stage == 1: setfield('export_quantity') # inactive revision only
                elif stage == 2: setfield('domestic_price') # active equal-value revision
                elif stage == 3: setfield('selector', 1) # same output, different active path
                elif stage == 4: setfield('domestic_price', row['domestic_price'][0]+1)
                elif stage == 5 and i%2 == 0: setfield('export_price', row['export_price'][0]+1)
                elif stage == 6 and i%3 == 0: setfield('export_quantity', access=False)
                elif stage == 7 and i%3 == 0: setfield('export_quantity')
                elif stage == 8 and i%4 == 0: row.pop('export_deduction')
                elif stage == 9 and i%4 == 0: row['export_deduction'] = (rng.randrange(10), 2, True)
                elif stage == 10 and i%2 == 1: setfield('selector', 0)
                elif stage == 11: setfield('domestic_deduction', row['domestic_deduction'][0]+1)
        yield rows


def execute(row, line):
    dependencies = {}
    def read(key):
        x = row.get(key)
        dependencies[key] = x
        return x[0] if x is not None and x[2] else None
    def walk(node):
        tag, *args = node
        if tag == 'read': return read(args[0])
        if tag == 'choose':
            selector = walk(args[0])
            return walk(args[1+selector]) if selector in (0,1) else None
        a,b = map(walk,args)
        if a is None or b is None: return None
        return a*b if tag == 'mul' else a-b
    answer = walk(AST)
    return {'line':line, 'contract':CONTRACT,'value':answer, 'deps':dependencies}


def read_stamp(row, keys, value_only=False):
    return tuple((k, (row[k][0] if value_only else row[k]) if k in row else None) for k in keys)


def evaluate(arm):
    count = validation = reads = peak_cache = 0
    receipts = []
    t = time.process_time()
    for seed in SEEDS:
        cache = {}
        for stage,rows in enumerate(history(seed)):
            for line,row in enumerate(rows):
                prior = cache.get(line)
                if prior is not None:
                    keys, old, receipt = prior
                    validation += len(keys)
                    hit = read_stamp(row, keys, arm == 'value_only') == old
                else: hit=False
                if not hit:
                    receipt = execute(row,line)
                    count += 1
                    reads += len(receipt['deps'])
                    if arm != 'full':
                        keys = FIELDS if arm == 'static' else tuple(sorted(receipt['deps']))
                        validation += len(keys)
                        cache[line] = keys,read_stamp(row,keys,arm == 'value_only'),receipt
                receipts.append({'seed':seed,'stage':stage,'receipt':receipt})
        if cache:
            peak_cache=max(peak_cache,len(json.dumps(cache,separators=(',',':')).encode()))
    return receipts, {'cpu_seconds':time.process_time()-t,'recalculated':count,
                      'validation_reads':validation,'arithmetic_reads':reads,
                      'total_reads':validation+reads,'final_cache_max_bytes':peak_cache}


def main(path):
    path.mkdir(parents=True,exist_ok=True)
    metrics={}
    for arm in ARMS:
        receipts, result=evaluate(arm)
        metrics[arm]=result
        (path/(arm+'.jsonl')).write_text(''.join(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n' for x in receipts))
    metrics['rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    (path/'timings.json').write_text(json.dumps(metrics,indent=2)+'\n')

if __name__=='__main__':
    import sys
    main(Path(sys.argv[1]))
