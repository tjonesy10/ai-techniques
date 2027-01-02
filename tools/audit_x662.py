"""Independent restricted-choice recount of published frozen evidence receipts."""
import json,hashlib,math,sys
from pathlib import Path
def audit(root):
    manifest=json.loads((root/'manifest.json').read_text())
    blind=json.loads(Path('runs/X659-dev-001/blind-decisions.json').read_text())
    score=json.loads((root/'score.json').read_text())
    results={}
    for depth in (1,2):
        raw=(root/f'raw-{depth}.tsv').read_bytes()
        proc=json.loads((root/f'process-{depth}.json').read_text())
        assert hashlib.sha256(raw).hexdigest()==proc['raw_sha256']
        lines=[x.decode('ascii').split('\t') for x in raw.splitlines() if not x.startswith(b'LOAD\t')]
        rows={x[0]:x for x in lines}
        assert len(rows)==len(lines)==10
        hits={}
        for row in manifest['rows']:
            a=rows[row['id']]
            z=list(map(float,a[6:10]));assert len(z)==4 and all(map(math.isfinite,z))
            ix=max(range(4),key=lambda i:z[i]);assert a[3]=='ABCD'[ix]
            chosen=row['packets'][row['order'][ix]]['indices']
            hits[row['id']]=chosen==blind[row['row']]['sentence_indices']
        correct=sum(hits.values())
        both=sum(hits[row['id']] and hits[f"{row['row']}-1"] for row in manifest['rows'] if row['view']==0)
        assert (correct,both)==(score['arms'][str(depth)]['correct_views'],score['arms'][str(depth)]['both_correct'])
        results[str(depth)]=dict(raw_rows=len(rows),correct_views=correct,both_correct=both)
    return results
if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
