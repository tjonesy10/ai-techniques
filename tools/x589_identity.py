"""Publication-identity metadata preflight; never reads gold fields."""
import collections
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import unicodedata

SEED='X589-crb-2026-12-31'
REV='579667ef0fd1c7a2301fe58b69377ce2d0073818'
HASH='30fca39b06c40af9f3c76d8415208470151729400e36fc78f320862c403fd9b9'


def digest(b):
    return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()


def norm(s):
    s=''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c))
    return ' '.join(re.findall(r'[^\W_]+',s, re.UNICODE))


def fields(text):
    # Narrow parser: balanced braced or quoted values; unsupported syntax holds.
    out={}
    for name in ('title','author','year','doi'):
        matches=list(re.finditer(r'(?im)^\s*'+name+r'\s*=\s*',text))
        if len(matches)!=1:
            continue
        start=matches[0].end()
        if start>=len(text):
            continue
        left=text[start]
        if left=='{':
            level=1
            for i in range(start+1,len(text)):
                if text[i]=='{': level+=1
                if text[i]=='}': level-=1
                if level==0:
                    out[name]=text[start+1:i].strip();break
        elif left=='"':
            end=text.find('"',start+1)
            if end!=-1: out[name]=text[start+1:end].strip()
        else:
            m=re.match(r'\d{4}(?=\s*[,}])',text[start:])
            if m: out[name]=m.group()
    return out


def proj(study, previous, bib, work):
    b=fields(bib.decode())
    title=norm(b.get('title',''))
    first=re.split(r'\s+and\s+',b.get('author',''),maxsplit=1,flags=re.I)[0].strip('{} ')
    family=norm(first.split(',')[0] if ',' in first else first.split()[-1] if first.split() else '')
    year=int(b['year']) if re.fullmatch(r'\d{4}',b.get('year','')) else None
    # The only DOI endpoints authorized are the X588 declared DOIs.
    declared=previous['doi']
    parsed=b.get('doi','').casefold().strip()
    result=dict(study=study,bib_digest=digest(bib),declared_doi=declared,
                title=digest(title) if title else None,family=digest(family) if family else None,
                year=year,canonical_doi=None,registry_digest=None,registry_title=None,
                registry_family=None,registry_years=[],license_count=0,disposition='unresolved')
    if result['bib_digest']!=previous['bib_digest']:
        result['disposition']='changed_bib';return result
    if not declared or parsed!=declared or not title or not family or year is None:
        return result
    if work is None:
        result['disposition']='unavailable';return result
    result['registry_digest']=digest(work)
    try:
        w=json.loads(work)['message']
        canonical=w['DOI'].casefold()
        t=norm(w['title'][0])
        a=norm(w['author'][0]['family'])
        ys=sorted({w[k]['date-parts'][0][0] for k in ('issued','published','published-online','published-print') if k in w and w[k].get('date-parts') and w[k]['date-parts'][0]})
        if not isinstance(canonical,str) or not canonical.startswith('10.') or not t or not a or not all(type(v) is int for v in ys):
            raise ValueError('invalid record')
    except (ValueError,TypeError,KeyError,IndexError,AttributeError):
        result['disposition']='malformed_registry';return result
    result.update(canonical_doi=canonical,registry_title=digest(t),registry_family=digest(a),registry_years=ys,license_count=len(w.get('license',[])))
    result['disposition']='verified' if title==t and family==a and any(abs(year-y)<=1 for y in ys) else 'identity_mismatch'
    return result


def groups(old, receipts):
    by_study={r['study']:r for r in receipts}
    rows=old['rows']; parent={r['index']:r['index'] for r in rows}
    def root(i):
        while parent[i]!=i:i=parent[i]
        return i
    def join(a,b):parent[root(b)]=root(a)
    for c in old['components']:
        for i in c['ids'][1:]:join(c['ids'][0],i)
    seen={}
    for r in rows:
        s=by_study.get(r['study'])
        if not s:continue
        for field,value in [('doi',s['declared_doi']),('doi',s['canonical_doi']),('title',s['title']),('title',s['registry_title'])]:
            if value:
                key=(field,value)
                if key in seen:join(seen[key],r['index'])
                seen[key]=r['index']
    members=collections.defaultdict(list)
    for r in rows:members[root(r['index'])].append(r)
    cs=[dict(ids=sorted(r['index'] for r in rs),cohort='quarantine' if any(r['group']=='textbook' or by_study.get(r['study'],{}).get('disposition')!='verified' for r in rs) else 'unassigned') for rs in members.values()]
    eligible=sorted((c for c in cs if c['cohort']=='unassigned'),key=lambda c:digest(SEED+':'+','.join(map(str,c['ids']))))
    if len(eligible)>=20:
        for c in eligible[:8]:c['cohort']='qualification'
        for c in eligible[8:20]:c['cohort']='reserve'
    return sorted(cs,key=lambda c:c['ids'][0])


def paths(catalog):
    if digest(catalog.read_bytes())!=HASH:
        raise ValueError('wrong catalog')
    with catalog.open(newline='',encoding='utf-8-sig') as f:
        return sorted({str(PurePosixPath(r['identification_spec']).parent.parent) for r in csv.DictReader(f) if r['dataset_group']=='research_papers'})


def run(old, previous, directory):
    receipts=[]
    for r in previous['receipts']:
        h=r['study']; bib=(directory/(h+'.bib')).read_bytes()
        w=directory/(digest(r['doi'])+'.json') if r['doi'] else None
        receipts.append(proj(h,r,bib,w.read_bytes() if w and w.exists() else None))
    return {'receipts':sorted(receipts,key=lambda r:r['study']),'components':groups(old,receipts)}


if __name__=='__main__':
    import sys
    old=json.loads(Path(sys.argv[1]).read_text())
    previous=json.loads(Path(sys.argv[2]).read_text())
    print(json.dumps(run(old,previous,Path(sys.argv[3])),sort_keys=True,indent=2))
