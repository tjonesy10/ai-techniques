"""Independent graph/cohort and public file audit; no private payload reads."""
import hashlib
import itertools
import json
import sys
from pathlib import Path

REV='b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2'
PREFIX='data/benchmark/main/scenes/'

def audit(m,folder=None,tree=None):
    assert set(m)=={'revision','rows','groups','receipts'} and m['revision']==REV
    rows=m['rows']; groups=m['groups']; rec=m['receipts']
    files={r['path']:r for r in rows}
    assert len(files)==len(rows)
    if tree is not None:
        assert tree['sha']==REV and not tree['truncated']
        expect_rows={}
        for r in tree['tree']:
            p=r['path'].split('/')
            if r['type']=='blob' and p[:1]==['data'] and len(p)>5 and p[1] in ('benchmark','ablations') and (p[1]!='benchmark' or p[2]=='main') and p[3]=='scenes' and p[-1] in ('story.md','schema.json','data.parquet'):
                expect_rows[r['path']]={'path':r['path'],'sha':r['sha'],'size':r['size']}
        assert files==expect_rows
    main={p.split('/')[4] for p in files if p.startswith(PREFIX)}
    assert len(main)==100
    keys={i:set() for i in main}
    abroad=set(); abroad_hash=set()
    for p,r in files.items():
        assert set(r)=={'path','sha','size'} and len(r['sha'])==40 and r['size']>0 and '/scenes/' in p and '/scenes_private/' not in p
        i=p.split('/')[4]
        k=p.rsplit('/',1)[1]
        if p.startswith(PREFIX):
            if k in ('story.md','data.parquet'):keys[i].add(r['sha'])
        else:
            abroad.add(i.split('__')[-1])
            if k in ('story.md','data.parquet'):abroad_hash.add(r['sha'])
    adjacency={i:{i} for i in main}
    for a,b in itertools.combinations(main,2):
        if keys[a]&keys[b]:adjacency[a].add(b);adjacency[b].add(a)
    remain=set(main); found=[]
    while remain:
        q=[min(remain)];seen=set()
        while q:
            i=q.pop()
            if i in seen:continue
            seen.add(i);q.extend(adjacency[i]-seen)
        remain-=seen;found.append(tuple(sorted(seen)))
    assert sorted(found)==sorted(tuple(g['ids']) for g in groups)
    def bad(g):return any(i in abroad or keys[i]&abroad_hash for i in g)
    eligible=sorted((g for g in found if not bad(g)),key=lambda g:hashlib.sha256(('X591-causalds-2026-12-31:'+','.join(g)).encode()).hexdigest())
    assert len(eligible)>=32
    for g in groups:
        ids=tuple(g['ids']); assert g['cohort']==('quarantine' if bad(ids) else 'qualification' if ids in eligible[:12] else 'reserve' if ids in eligible[12:32] else 'unassigned')
    q=[g['ids'] for g in groups if g['cohort']=='qualification']
    assert len(q)==12 and all(len(g)==1 for g in q)
    wanted=sorted(p for p in files if p.startswith(PREFIX) and p.split('/')[4] in {g[0] for g in q} and p.rsplit('/',1)[1] in ('story.md','schema.json'))
    assert len(wanted)==24 and [r['path'] for r in rec]==wanted
    if folder is not None:assert sorted(p.name for p in folder.iterdir())==[f'{i:02d}.blob' for i in range(24)]
    for i,r in enumerate(rec):
        assert set(r)=={'path','sha','size','sha256','shape'} and {k:r[k] for k in files[r['path']]}==files[r['path']]
        assert len(r['sha256'])==64 and all(c in '0123456789abcdef' for c in r['sha256'])
        schema=r['path'].endswith('schema.json')
        assert (isinstance(r['shape'],dict) and bool(r['shape'])) if schema else r['shape'] is None
        if folder is not None:
            b=(folder/f'{i:02d}.blob').read_bytes()
            assert hashlib.sha256(b).hexdigest()==r['sha256']
            assert len(b)==r['size'] and hashlib.sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()==r['sha']
            if schema:
                def decode(seq):
                    assert len(dict(seq))==len(seq)
                    return dict(seq)
                d=json.loads(b,object_pairs_hook=decode)
                assert d and {k:type(v).__name__ for k,v in d.items()}==r['shape']
                assert any(isinstance(v,(list,dict)) and v for v in d.values())
            else:assert b.decode().strip()
    return {'groups':{k:sum(g['cohort']==k for g in groups) for k in ('qualification','reserve','unassigned','quarantine')},'receipts':len(rec),'payload_bytes':sum(r['size'] for r in rec),'schema_receipts':sum(r['shape'] is not None for r in rec),'main_scenes':len(main)}

if __name__=='__main__':
    print(json.dumps(audit(json.loads(Path(sys.argv[1]).read_text()),Path(sys.argv[2]),json.loads(Path(sys.argv[3]).read_text())),sort_keys=True,indent=2))
