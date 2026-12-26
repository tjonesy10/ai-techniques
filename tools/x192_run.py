"""Simulated, factored yes/no clarification; no reviewer information in question selection."""
import argparse, collections, gzip, hashlib, json, pathlib, resource, time
from fractions import Fraction
from .x191_run import label, adapted
from .x178_run import numeric_cells

POLICIES = ('ranked', 'marginal', 'balanced')
CAPS = (3, 5, 6, 8, 12)

def choose(pairs, weights, confirmed, policy):
    if policy == 'ranked':
        pair = min(pairs, key=lambda p: (-weights[p], p))
        return next((role, pair[role]) for role in (0, 1) if role not in confirmed)
    mass = collections.Counter()
    total = sum(weights[p] for p in pairs)
    for pair in pairs:
        for role in (0, 1):
            if role not in confirmed:
                mass[(role, pair[role])] += weights[pair]
    if policy == 'marginal':
        return min(mass, key=lambda k: (-mass[k], k))
    return min(mass, key=lambda k: (-min(mass[k], total-mass[k]), -mass[k], k))

def clarify(pairs, weights, op, values, gate, policy, cap, reviewer):
    events = []
    def ask(role, coordinate):
        response = reviewer(role, coordinate)
        assert type(response) is bool and len(events) < cap
        events.append([role, coordinate, response])
        return response
    def result(status, release=None):
        return {'events': events, 'status': status, 'release': release, 'units': len(events)}
    if not gate or not pairs:
        return result('not-gated' if not gate else 'no-pairs')
    if not ask(-1, None):
        return result('scope-hold')
    confirmed = {}
    remaining = list(pairs)
    while remaining and len(events) < cap:
        role, coord = choose(remaining, weights, confirmed, policy)
        yes = ask(role, coord)
        if yes:
            confirmed[role] = coord
        remaining = [p for p in remaining if (p[role] == coord) == yes]
        if len(confirmed) == 2 and remaining:
            pair = confirmed[0], confirmed[1]
            assert remaining == [pair]
            a,b = map(values.__getitem__,pair)
            return result('released', {'op': op, 'coords': pair, 'value': str(a-b if op=='-' else a/b)})
    return result('exhausted' if not remaining else 'budget-hold')

def make_reviewer(target, op, flip):
    flipped = False
    def answer(role, coord):
        nonlocal flipped
        if role == -1:
            return target is not None and target[1] == op
        truth = target is not None and target[0][role] == coord
        if flip and not flipped:
            flipped = True
            return not truth
        return truth
    return answer

def arms():
    yield from ((scope, cap, policy, False) for scope in ('fixed','loose') for cap in CAPS for policy in POLICIES)
    yield from (('fixed',6,policy,True) for policy in POLICIES)

def run(source, rows):
    out = []
    for q,row in zip(source,rows,strict=True):
        assert q['id']==row['id']
        table=adapted(q['table']);target=label(q,table)
        coords, vals=numeric_cells(table); assert list(map(tuple,row['coords']))==coords
        values=dict(zip(coords,vals));op=row['op']
        pairs=[(coords[i],coords[j]) for i in row['top'] for j in row['top'] if i!=j and (op!='/' or vals[j]!=0)]
        assert len(pairs)==len(row['boost'])==row['pair_count']
        weights={p:max(1,round(s*10**12)) for p,s in zip(pairs,row['boost'])}
        loose=min(row['probs'],key=lambda o:(-row['probs'][o],o))!='OTHER'
        results=[]
        for scope,cap,policy,noisy in arms():
            flip=noisy and hashlib.sha256(q['id'].encode()).digest()[0]<32
            r=clarify(pairs,weights,op,values,row['gate'] if scope=='fixed' else loose,policy,cap,make_reviewer(target,op,flip))
            results.append({'scope':scope,'cap':cap,'policy':policy,'noisy':noisy,**r})
        out.append({'id':q['id'],'results':results})
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('finqa',type=pathlib.Path);p.add_argument('ranking',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
    start=time.perf_counter()
    source=json.loads((a.finqa/'test.json').read_text());raw=gzip.decompress((a.ranking/'receipts.json.gz').read_bytes());rows=json.loads(raw)
    output=run(source,rows);data=json.dumps(output,sort_keys=True,separators=(',',':')).encode()
    elapsed=time.perf_counter()-start;rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    assert elapsed<240 and rss<3*1024**2
    a.output.mkdir(parents=True,exist_ok=True);(a.output/'receipts.json.gz').write_bytes(gzip.compress(data,mtime=0))
    stats={'ranking_sha256':hashlib.sha256(raw).hexdigest(),'receipt_sha256':hashlib.sha256(data).hexdigest(),'wall_s':elapsed,'peak_rss_kib':rss,'question_count':len(output)}
    (a.output/'timing.json').write_text(json.dumps(stats,indent=2)+'\n');print(stats)
if __name__=='__main__':main()
