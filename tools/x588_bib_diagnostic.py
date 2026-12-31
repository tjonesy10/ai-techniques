"""Post-freeze descriptive bibliography identity audit; not a new split."""
import collections
import hashlib
import json
from pathlib import Path
import re
import sys


def summarize(manifest, index, directory):
    by_id = {r['index']:r for r in manifest['rows']}
    cohort = {by_id[i]['study']:c['cohort'] for c in manifest['components'] for i in c['ids']}
    groups = collections.defaultdict(list)
    receipts = []
    for line in index.read_text().splitlines():
        h, path = line.split(' ', 1)
        assert hashlib.sha256(path.encode()).hexdigest() == h
        file = directory / (h + '.bib')
        row = {'study':h, 'cohort':cohort[h], 'bib_digest':None, 'doi':None}
        if file.exists():
            blob = file.read_bytes()
            row['bib_digest'] = hashlib.sha256(blob).hexdigest()
            ds = re.findall(r'(?im)^\s*doi\s*=\s*[{"]\s*(10\.[^}\s",]+)', blob.decode())
            if len(ds)==1:
                row['doi'] = ds[0].casefold()
                groups[row['doi']].append(h)
        receipts.append(row)
    duplicates = [{'doi':d,'studies':hs,'cohorts':sorted({cohort[h] for h in hs})}
                  for d,hs in sorted(groups.items()) if len(hs)>1]
    return dict(receipts=receipts, bibliography_count=sum(r['bib_digest'] is not None for r in receipts),
                unique_declared_doi=len(groups), unresolved=sum(r['doi'] is None for r in receipts),
                duplicates=duplicates,
                cross_cohort=[d for d in duplicates if len(d['cohorts'])>1],
                qualification_reserve_collision=[d for d in duplicates if {'qualification','reserve'}.issubset(d['cohorts'])])


if __name__ == '__main__':
    manifest=json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps(summarize(manifest,Path(sys.argv[2]),Path(sys.argv[3])),sort_keys=True,indent=2))
