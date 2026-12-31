"""Produce a question-hash projection only; never access catalog labels."""
import csv
import hashlib
import json
import sys
from pathlib import Path

CATALOG = '30fca39b06c40af9f3c76d8415208470151729400e36fc78f320862c403fd9b9'

def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()

def project(path, old, prior):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != CATALOG:
        raise ValueError('catalog digest mismatch')
    selected = {i for c in prior['components'] if c['cohort'] == 'qualification' for i in c['ids']}
    rows = {r['index']: r for r in old['rows']}
    identity = {r['study']: r['canonical_doi'] for r in prior['receipts'] if r['disposition'] == 'verified'}
    result = []
    with open(path, newline='', encoding='utf-8') as f:
        for line in csv.DictReader(f):
            i = int(line['index'])
            if i not in selected:
                continue
            p = {'index': i, 'doi': identity[rows[i]['study']],
                 'question_hash': sha(' '.join(line['causal_question'].casefold().split())),
                 'data_hash': sha(line['data_path']), 'metadata_hash': sha(line['metadata_path'])}
            if any(p[k] != rows[i][v] for k, v in [('question_hash','formal'),('data_hash','data'),('metadata_hash','metadata')]):
                raise ValueError('projection mismatch')
            result.append(p)
    if len(result) != len(selected) or {p['index'] for p in result} != selected:
        raise ValueError('cohort mismatch')
    return sorted(result, key=lambda p:p['index'])

if __name__ == '__main__':
    print(json.dumps(project(sys.argv[1], *(json.loads(Path(p).read_text()) for p in sys.argv[2:4])), sort_keys=True, indent=2))
