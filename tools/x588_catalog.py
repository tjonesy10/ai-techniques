"""Project a pinned benchmark catalog into an exposure-only manifest."""
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath

SEED = 'X588-crb-2026-12-31'
FIELDS = ('index', 'dataset_group', 'causal_question', 'vague_question',
          'data_path', 'metadata_path', 'identification_spec', 'estimation_code')
PATHS = FIELDS[4:]


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def norm(s):
    if not isinstance(s, str) or not s.strip():
        raise ValueError('missing text')
    return ' '.join(s.casefold().split())


def project(row, files):
    if any(k not in row for k in FIELDS):
        raise ValueError('missing field')
    idx = int(row['index'])
    group = row['dataset_group']
    if group not in ('research_papers', 'textbook'):
        raise ValueError('unexpected group')
    paths = [row[k] for k in PATHS]
    for p in paths:
        if not isinstance(p, str) or p not in files or PurePosixPath(p).is_absolute() or '..' in PurePosixPath(p).parts:
            raise ValueError('unavailable path')
    data, meta, ident, est = map(PurePosixPath, paths)
    if (data.parent.parent != meta.parent or data.name != 'data.csv' or meta.name != 'metadata.txt' or
        ident.name != 'identification.json' or ident.parent != est.parent or est.name != 'estimation.py' or
        ident.parts[:2] != ('solutions', group)):
        raise ValueError('inconsistent reference paths')
    study = str(ident.parent.parent)
    return {'index': idx, 'group': group, 'study': sha(study),
            'data': sha(str(data)), 'metadata': sha(str(meta)),
            'formal': sha(norm(row['causal_question'])), 'vague': sha(norm(row['vague_question'])),
            'identification_path': sha(str(ident)), 'estimation_path': sha(str(est))}


def keys(r):
    return {('study', r['study']), ('data', r['data']), ('metadata', r['metadata']),
            ('text', r['formal']), ('text', r['vague'])}


def build(rows):
    if len({r['index'] for r in rows}) != len(rows):
        raise ValueError('duplicate ID')
    pending = {r['index']: r for r in rows}
    components = []
    while pending:
        idx = min(pending)
        members = [pending.pop(idx)]
        shared = keys(members[0])
        while True:
            joined = [i for i, r in pending.items() if shared & keys(r)]
            if not joined:
                break
            for i in joined:
                r = pending.pop(i)
                members.append(r)
                shared |= keys(r)
        ids = sorted(r['index'] for r in members)
        components.append({'ids': ids, 'cohort': 'excluded_textbook' if any(r['group'] == 'textbook' for r in members) else 'unassigned'})
    research = sorted((c for c in components if c['cohort'] == 'unassigned'),
                      key=lambda c: sha(SEED + ':' + ','.join(map(str, c['ids']))))
    for c in research[:8]:
        c['cohort'] = 'qualification'
    for c in research[8:20]:
        c['cohort'] = 'reserve'
    return {'rows': sorted(rows, key=lambda r: r['index']),
            'components': sorted(components, key=lambda c: c['ids'][0])}


def read_csv(path, files):
    with open(path, newline='', encoding='utf-8-sig') as f:
        return [project(r, files) for r in csv.DictReader(f)]


def main():
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('csv')
    p.add_argument('api')
    p.add_argument('out')
    args = p.parse_args()
    api = json.loads(Path(args.api).read_text())
    if api['sha'] != '579667ef0fd1c7a2301fe58b69377ce2d0073818':
        raise ValueError('wrong revision')
    files = {x['rfilename'] for x in api['siblings']}
    result = build(read_csv(args.csv, files))
    Path(args.out).write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')


if __name__ == '__main__':
    main()
