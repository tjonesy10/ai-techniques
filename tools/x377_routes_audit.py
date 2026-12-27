"""Independent route saturation audit: all true derived nodes need a rooted finite proof."""
import argparse,json,pathlib
def close(inputs, rules):
    valid=set(inputs)
    while True:
        prior=len(valid)
        for goal,alternates in reversed(list(rules.items())):
            for premise in alternates:
                if set(premise).issubset(valid):
                    valid.add(goal);break
        if len(valid)==prior:return valid-set(inputs)
def audit(f,r):
    assert len(r['rows'])==120
    active=set(f['atoms']);truth=close(active,f['routes']);assert set(r['initial'])==truth
    counts={k:[0,0] for k in r['stats']}
    for row in r['rows']:
        assert row['change'] and set(row['change'])<=set(f['atoms'])
        for atom in row['change']:
            if atom in active:active.remove(atom)
            else:active.add(atom)
        exact=close(active,f['routes'])
        for arm,state in row['states'].items():
            got=set(state);assert len(got)==len(state);counts[arm][0]+=len(got-exact);counts[arm][1]+=len(exact-got)
            if arm in ('full','cone'):assert got==exact
        assert 'D:ungrounded:a' not in exact and 'D:ungrounded:b' not in exact
    assert all([r['stats'][k]['false'],r['stats'][k]['missed']]==v for k,v in counts.items())
    assert counts['stale'][0]>0 and counts['addition'][0]>0
    assert active==set(f['atoms'])
    return dict(events=len(r['rows']),nodes=len(f['routes']),comparisons=len(r['rows'])*len(f['routes']),counts=counts)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('fixture',type=pathlib.Path);p.add_argument('report',type=pathlib.Path);a=p.parse_args()
    print(json.dumps(audit(json.loads(a.fixture.read_text()),json.loads(a.report.read_text())),sort_keys=True))
