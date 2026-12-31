"""Separate JSON projection and exhaustive cross-row exposure checks."""
import hashlib
import json
from collections import Counter
from pathlib import Path
from itertools import combinations

ROW_FIELDS = {'index','group','study','data','metadata','formal','vague','identification_path','estimation_path'}
COHORTS = {'qualification','reserve','unassigned','excluded_textbook'}


def digest(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def projection(raw, files):
    # JSON catalog is a dict keyed by index, per publisher README.
    if not isinstance(raw, dict):
        raise ValueError('not index keyed')
    out = []
    for k, v in raw.items():
        if 'index' in v and int(v['index']) != int(k):
            raise ValueError('inconsistent index')
        a, b, c, d = (v[x] for x in ('data_path','metadata_path','identification_spec','estimation_code'))
        if not all(x in files for x in (a,b,c,d)):
            raise ValueError('missing path')
        out.append(dict(index=int(k), group=v['dataset_group'], study=digest(c.rsplit('/',2)[0]),
                        data=digest(a), metadata=digest(b), formal=digest(' '.join(v['causal_question'].casefold().split())),
                        vague=digest(' '.join(v['vague_question'].casefold().split())),
                        identification_path=digest(c), estimation_path=digest(d)))
    return sorted(out,key=lambda r:r['index'])


def audit(manifest, references):
    rows, components = manifest['rows'],manifest['components']
    assert set(manifest) == {'rows','components'}
    assert all(set(r) == ROW_FIELDS for r in rows), 'unexpected field'
    assert all(set(c) == {'ids','cohort'} and c['cohort'] in COHORTS and c['ids'] for c in components)
    assert rows == references
    # Every pair with a shared identity must be in the same group, not merely same split.
    membership = {}
    for j,c in enumerate(components):
        for i in c['ids']:
            assert i not in membership
            membership[i] = j
    assert sorted(membership) == sorted(r['index'] for r in rows)
    shared_pairs = 0
    for a,b in combinations(rows,2):
        shared = any(a[k] == b[k] for k in ('study','data','metadata')) or bool({a['formal'],a['vague']} & {b['formal'],b['vague']})
        if shared:
            shared_pairs += 1
            assert membership[a['index']] == membership[b['index']], 'source leakage'
    by_id = {r['index']:r for r in rows}
    counts = Counter(c['cohort'] for c in components)
    assert counts['qualification'] == 8 and counts['reserve'] == 12
    for c in components:
        has_textbook = any(by_id[i]['group'] == 'textbook' for i in c['ids'])
        assert has_textbook == (c['cohort'] == 'excluded_textbook')
        # Check connectedness separately by exhaustive reachability.
        reached = {c['ids'][0]}
        while True:
            new = set(reached)
            for i in reached:
                a=by_id[i]
                for j in c['ids']:
                    b=by_id[j]
                    if any(a[k] == b[k] for k in ('study','data','metadata')) or {a['formal'],a['vague']} & {b['formal'],b['vague']}:
                        new.add(j)
            if new == reached:
                break
            reached = new
        assert reached == set(c['ids'])
    expected = sorted((c for c in components if c['cohort'] != 'excluded_textbook'),key=lambda c:digest('X588-crb-2026-12-31:'+','.join(map(str,c['ids']))))
    assert all(c['cohort'] == ('qualification' if i<8 else 'reserve' if i<20 else 'unassigned') for i,c in enumerate(expected))
    return {'rows':len(rows),'datasets':len({r['data'] for r in rows}),'components':len(components),
            'multirow':sum(len(c['ids'])>1 for c in components),'shared_pairs':shared_pairs,
            'component_counts':dict(counts),'row_counts':dict(Counter(c['cohort'] for c in components for _ in c['ids']))}


if __name__=='__main__':
    import sys
    api=json.loads(Path(sys.argv[2]).read_text())
    ref=projection(json.loads(Path(sys.argv[1]).read_text()),{x['rfilename'] for x in api['siblings']})
    print(json.dumps(audit(json.loads(Path(sys.argv[3]).read_text()),ref),sort_keys=True))
