"""Mechanical receipt audit, not an independent source-content judgment."""
import json
import sys
from pathlib import Path

def audit(old, prior, projection, review):
    groups = [set(c['ids']) for c in prior['components'] if c['cohort'] == 'qualification']
    expected = set.union(*groups)
    rows = {r['index']:r for r in old['rows']}
    doi = {r['study']:r['canonical_doi'] for r in prior['receipts'] if r['disposition']=='verified'}
    assert len(groups)==8 and len(expected)==14
    assert len(projection)==14 and {p['index'] for p in projection}==expected
    for p in projection:
        r=rows[p['index']]
        assert set(p)=={'index','doi','question_hash','data_hash','metadata_hash'}
        assert (p['doi'],p['question_hash'],p['data_hash'],p['metadata_hash'])==(doi[r['study']],r['formal'],r['data'],r['metadata'])
    assert len(review)==8 and {frozenset(g['ids']) for g in review}=={frozenset(g) for g in groups}
    admitted=[]; complete=0; exact=0; rights=0; accessed=0
    for g in review:
        assert set(g)=={'ids','doi','source','access','locator','archive','rights','rights_locator','rows'}
        assert g['access'] in ('methods','abstract_or_excerpt','unavailable')
        assert isinstance(g['rights'],bool)
        assert g['rights'] == bool(g['rights_locator'])
        assert g['source'].startswith('https://') and g['locator']
        if g['access']!='unavailable': accessed+=1
        rights+=g['rights']
        assert len(g['rows'])==len(g['ids']) and {r['index'] for r in g['rows']}==set(g['ids'])
        for r in g['rows']:
            assert set(r)=={'index','contrast','outcome','population','window','assumptions','scope_complete','data_identity','identity_locator','hold_reason','disposition'}
            assert doi[rows[r['index']]['study']]==g['doi']
            assert all(isinstance(r[k],str) and r[k].strip() for k in ('contrast','outcome','population','window','assumptions'))
            assert all(isinstance(r[k],bool) for k in ('scope_complete','data_identity'))
            assert r['data_identity']==bool(r['identity_locator'])
            complete+=r['scope_complete'];exact+=r['data_identity']
            good=(g['access']=='methods' and g['rights'] and r['scope_complete'] and r['data_identity'])
            assert r['disposition']==('admit' if good else 'hold')
            assert bool(r['hold_reason']) != good
            if good: admitted.append(r['index'])
    admitted_groups=sum(any(i in admitted for i in g) for g in groups)
    return {'source_groups_accessed':accessed,'explicit_rights_groups':rights,'complete_scope_rows':complete,'exact_identity_rows':exact,'admitted_rows':len(admitted),'admitted_groups':admitted_groups,'coverage_gate':admitted_groups>=6 and len(admitted)>=10}

if __name__=='__main__':
    print(json.dumps(audit(*(json.loads(Path(p).read_text()) for p in sys.argv[1:5])),sort_keys=True,indent=2))
