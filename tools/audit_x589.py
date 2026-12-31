"""Independent audit of disposition, identity graph and partition, using receipts."""
import collections
import hashlib
import itertools


def audit(old, prior, new):
    assert set(new)=={'receipts','components'}
    rr={r['study']:r for r in new['receipts']}
    pp={r['study']:r for r in prior['receipts']}
    assert len(rr)==len(new['receipts'])==len(pp)==85
    assert set(rr)==set(pp)
    fields={'study','bib_digest','declared_doi','title','family','year','canonical_doi','registry_digest','registry_title','registry_family','registry_years','license_count','disposition'}
    for s,r in rr.items():
        assert set(r)==fields
        assert r['bib_digest']==pp[s]['bib_digest'] and r['declared_doi']==pp[s]['doi']
        for k in ('bib_digest','title','family','registry_digest','registry_title','registry_family'):
            v=r[k]
            assert v is None or len(v)==64 and all(c in '0123456789abcdef' for c in v)
        good=bool(r['declared_doi'] and r['canonical_doi'] and r['registry_digest'] and r['title'] and r['family'] and r['year'] and r['title']==r['registry_title'] and r['family']==r['registry_family'] and any(abs(r['year']-y)<=1 for y in r['registry_years']))
        assert (r['disposition']=='verified')==good
    row={r['index']:r for r in old['rows']}
    oldsets={i:frozenset(c['ids']) for c in old['components'] for i in c['ids']}
    def identity(i):
        s=rr.get(row[i]['study'],{})
        return {('doi',s[k]) for k in ('declared_doi','canonical_doi') if s.get(k)} | {('title',s[k]) for k in ('title','registry_title') if s.get(k)}
    identities={i:identity(i) for i in row}
    adj={i:set() for i in row}
    for a,b in itertools.combinations(row,2):
        if b in oldsets[a] or identities[a]&identities[b]:
            adj[a].add(b);adj[b].add(a)
    computed=[]
    remain=set(row)
    while remain:
        start=min(remain);seen={start};todo=[start]
        while todo:
            i=todo.pop()
            for j in adj[i]-seen:seen.add(j);todo.append(j)
        remain-=seen
        computed.append(sorted(seen))
    assert sorted(computed)==sorted(c['ids'] for c in new['components'])
    eligible=[]
    for c in new['components']:
        assert set(c)=={'ids','cohort'}
        bad=any(row[i]['group']=='textbook' or rr.get(row[i]['study'],{}).get('disposition')!='verified' for i in c['ids'])
        assert bad==(c['cohort']=='quarantine')
        if not bad:eligible.append(c)
    eligible.sort(key=lambda c:hashlib.sha256(('X589-crb-2026-12-31:'+','.join(str(x) for x in c['ids'])).encode()).hexdigest())
    for i,c in enumerate(eligible):
        expect='unassigned' if len(eligible)<20 else 'qualification' if i<8 else 'reserve' if i<20 else 'unassigned'
        assert c['cohort']==expect
    return dict(dispositions=dict(collections.Counter(r['disposition'] for r in rr.values())),
                groups=dict(collections.Counter(c['cohort'] for c in new['components'])),
                rows=dict(collections.Counter(c['cohort'] for c in new['components'] for _ in c['ids'])),
                registry_license_present=sum(r['license_count']>0 for r in rr.values()),
                enough_groups=len(eligible)>=20)


if __name__=='__main__':
    import sys,json
    from pathlib import Path
    print(json.dumps(audit(*(json.loads(Path(x).read_text()) for x in sys.argv[1:4])),sort_keys=True))
