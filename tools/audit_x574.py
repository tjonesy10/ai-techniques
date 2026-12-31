"""Separate membership scan and sentence-match recount for X574."""
import copy
import hashlib
import json
import re
import sys
import tarfile
import unicodedata
from collections import defaultdict
from pathlib import Path

def h(b):return hashlib.sha256(b).hexdigest()
def norm(s):return ' '+' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',s).casefold()))+' '

def expected(source, archive):
    # Only qualifications addressed by row; no use of either gold field.
    cohort=json.loads((Path(__file__).resolve().parents[1]/'runs/X572-dev-001/forward.json').read_text())['qualification']
    lines=source.read_bytes().splitlines()
    req={q['row']:(q,json.loads(lines[q['row']])) for q in cohort}
    words={i:'_'.join(r['word'].lower().split()) for i,(q,r) in req.items()}
    targets=set(words.values())
    files={}
    with tarfile.open(archive) as tar:
        for name in ('data.noun','data.verb','index.noun','index.verb','index.sense'):
            m=tar.getmember('dict/'+name)
            files[name]=tar.extractfile(m).read()
    inverse=defaultdict(dict)
    # Scan data independently, checking each physical offset.
    for name,p in [('noun','n'),('verb','v')]:
        cursor=0
        for line in files['data.'+name].splitlines(keepends=True):
            if not line.startswith(b' '):
                f,g=line.decode('ascii').split('|',1)
                parts=f.split()
                assert int(parts[0])==cursor and parts[2]==p
                for w in set(s.lower() for s in parts[4:4+2*int(parts[3],16):2])&targets:
                    inverse[w][(p,cursor)]=g.strip()
            cursor+=len(line)
    sense=defaultdict(set)
    for line in files['index.sense'].decode('ascii').splitlines():
        key, offset, _, _=line.split()
        w,tag=key.split('%',1)
        if w in targets and tag[0] in '12':
            sense[w].add(('n' if tag[0]=='1' else 'v',int(offset)))
    out=[]
    for i,(q,r) in sorted(req.items()):
        w=words[i];bank=inverse[w]
        assert set(bank)==sense[w], ('sense index disagreement',i)
        candidates=[];checks=[dict(quoted=0,full=0,definition=0) for _ in range(2)]
        for (p,o),g in sorted(bank.items()):
            definition=g.partition('"')[0].rstrip(' ;')
            candidates.append(dict(pos=p,offset=o,gloss_sha256=h(g.encode()),definition_sha256=h(definition.encode())))
            # Split quoted sections, distinct implementation from regex.
            quoted=g.split('"')[1::2]
            for k,field in enumerate(('sentence1','sentence2')):
                s=norm(r[field])
                checks[k]['quoted']+=s in [norm(x) for x in quoted]
                checks[k]['full']+=s in norm(g)
                checks[k]['definition']+=s in norm(definition)
        out.append(dict(row=i,pair_sha256=q['pair_sha256'],group_sha256=q['group_sha256'],lemma_sha256=h(w.encode()),status='inventory' if bank else 'hold_missing',candidates=candidates,exposure=checks))
    return dict(source_sha256=h(source.read_bytes()),archive_sha256=h(archive.read_bytes()),members={k:{'bytes':len(v),'sha256':h(v)} for k,v in files.items()},receipts=out)

def verify(receipt, reference):
    if receipt != reference:
        raise ValueError('receipt differs from independent source scan')

def audit(source,archive,forward,reverse):
    exp=expected(source,archive)
    got=json.loads(forward.read_text())
    verify(got,exp)
    verify(json.loads(reverse.read_text()),exp)
    assert len(got['receipts'])==32
    mutants=[]
    for kind in ('missing','offset','stale','exposure'):
        c=copy.deepcopy(got)
        first=next(r for r in c['receipts'] if r['candidates'])
        if kind=='missing':first['candidates'].pop()
        if kind=='offset':first['candidates'][0]['offset']+=1
        if kind=='stale':c['archive_sha256']='0'*64
        if kind=='exposure':first['exposure'][0]['full']+=1
        try:
            verify(c,exp)
        except ValueError:
            mutants.append(kind)
        else:
            raise AssertionError('accepted mutant '+kind)
    return {'receipts':32,'candidate_records':sum(len(r['candidates']) for r in got['receipts']),'mutants_rejected':mutants,'exact_independent_and_reversed':True}

if __name__=='__main__':
    print(json.dumps(audit(*map(Path,sys.argv[1:5])),indent=2))
