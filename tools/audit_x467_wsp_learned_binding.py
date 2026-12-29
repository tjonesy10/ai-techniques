"""Independent surface/template and conventional relational trace audit."""
import collections,gzip,hashlib,json,sys,time
from pathlib import Path
from runtime.wsp_factored import Atom,Rule,indexed_trace
from tools.x467_wsp_learned_binding import fixtures

def direction(text):
    # Independent reference from ordered semantic roles (not classifier outputs).
    t=text.split()
    if set(t)&{'not','whether','unknown','or'}:return 2
    # Retain exact token names and semantic role order.
    checks=[('sends','receives'),('source','target'),('origin','destination'),
            ('starting','ending'),('leaves','arrives'),('sender','receiver')]
    for a,b in checks:
        if a in t or b in t:
            if a in t and b in t:return int(t.index(b)<t.index(a))
            return int(b in t)
    if 'from' in t and ('to' in t or 'toward' in t):
        return int(t.index('from')>min(t.index(v) for v in ('to','toward') if v in t))
    raise AssertionError(text)

def restore(obj):
    if obj is None:return None
    atoms=[Atom(p,tuple(v)) for p,v in obj]
    return Rule(tuple(atoms[:2]),atoms[2])

def runtrace(schema,r,facts):
    try:return hashlib.sha256(b''.join(indexed_trace(4,schema,[r],facts))).hexdigest()
    except ValueError:return None

def audit(rows):
    n=collections.Counter()
    assert len(rows)==256
    for row, (cohort,i,gold,schema,facts,surface) in zip(rows,fixtures()):
        assert (row['cohort'],row['i'])==(cohort,i)
        texts=[s[0] for s in surface];assert row['texts']==texts
        labels=[direction(t) for t in texts];assert row['labels']==labels
        atoms=[]
        for t,l in zip(texts,labels):
            ps=[s[1:] for s in t.split() if s.startswith('#')]
            vs=[s[1:] for s in t.split() if s.startswith('@')]
            atoms.append(None if l==2 else Atom(ps[0],tuple(vs[::(-1 if l else 1)])))
        expected=Rule(tuple(atoms[:2]),atoms[2]) if all(atoms) else None
        assert expected==restore(row['gold'])
        assert expected==(None if cohort=='invalid' else gold)
        assert row['ref']==(runtrace(schema,expected,facts) if expected else None)
        for key,p in row['pred'].items():
            pa=[]
            for t,l in zip(texts,p['labels']):
                assert l in (0,1,2)
                names=[s[1:] for s in t.split() if s.startswith('@')]
                pred=next(s[1:] for s in t.split() if s.startswith('#'))
                pa.append(None if l==2 else Atom(pred,tuple(names[::(-1 if l else 1)])))
            r=Rule(tuple(pa[:2]),pa[2]) if all(pa) else None
            assert r==restore(p['rule'])
            assert (runtrace(schema,r,facts) if r else None)==p['trace']
            n['proposals']+=1
            n['wrong_executable']+=int(r is not None and r!=expected and p['trace'] is not None)
            n['wrong_same_trace']+=int(r is not None and r!=expected and p['trace'] is not None and p['trace']==row['ref'])
        n['cases']+=1
    return n
if __name__=='__main__':
    out=Path(sys.argv[1]);st=time.process_time();raw=gzip.decompress((out/'receipts.json.gz').read_bytes());rows=json.loads(raw)
    counts=audit(rows);rejected=0
    for key in ('labels','ref'):
        bad=json.loads(raw)
        if key=='labels':bad[0]['labels'][0]=(bad[0]['labels'][0]+1)%3
        else:bad[0]['ref']='0'*64
        try:audit(bad)
        except AssertionError:rejected+=1
    assert rejected==2
    (out/'audit.json').write_text(json.dumps(dict(counts=counts,corruptions_rejected=rejected,cpu_s=time.process_time()-st,sha256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True)+'\n')
