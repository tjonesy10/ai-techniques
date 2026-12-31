"""Inspect candidate-source exposure without using benchmark answers."""
import hashlib
import json
import re
import sys
import tarfile
import unicodedata
from pathlib import Path
from tools.x573_dory_wic import selected, digest, SOURCE

ARCHIVE = '3f7d8be8ef6ecc7167d39b10d66954ec734280b5bdcd57f7d9eafe429d11c22a'
FILES = ('data.noun','data.verb','index.noun','index.verb','index.sense')

def sha(b):
    return hashlib.sha256(b).hexdigest()

def archive(path):
    if digest(path) != ARCHIVE:
        raise ValueError('archive identity')
    files = {}
    with tarfile.open(path, 'r:gz') as tar:
        for m in tar:
            if m.name not in {'dict/'+f for f in FILES}:
                continue
            if not m.isfile() or m.size > 40*1024**2 or m.name[5:] in files:
                raise ValueError('invalid member')
            with tar.extractfile(m) as f:
                files[m.name[5:]] = f.read(m.size+1)
                if len(files[m.name[5:]]) != m.size:
                    raise ValueError('member length')
    if set(files) != set(FILES) or sum(map(len,files.values())) > 100*1024**2:
        raise ValueError('incomplete archive')
    for name, data in files.items():
        if name!='index.sense' and b'WordNet 3.1 Copyright 2011 by Princeton University' not in data[:4096]:
            raise ValueError('version/license header')
    return files

def tokens(s):
    return re.findall(r'\w+',unicodedata.normalize('NFKC',s).casefold())

def contains(a, b):
    return bool(b) and any(a[i:i+len(b)]==b for i in range(len(a)-len(b)+1))

def word_key(word):
    return '_'.join(word.lower().split())

def line_at(data, offset, lemma, pos):
    end=data.index(b'\n',offset)
    if offset and data[offset-1]!=10:
        raise ValueError('not line boundary')
    line=data[offset:end].decode('ascii')
    fields, gloss = line.split('|',1)
    f=fields.split()
    if int(f[0])!=offset or f[2]!=pos or lemma not in {v.lower() for v in f[4:4+2*int(f[3],16):2]}:
        raise ValueError('offset/lemma/POS mismatch')
    return gloss.strip()

def build(source, path, reverse=False):
    files=archive(path)
    rows=list(selected(source))
    if reverse:rows.reverse()
    targets={word_key(r['word']) for _,r in rows}
    index={}
    for coll,pos in [('noun','n'),('verb','v')]:
        for line in files['index.'+coll].decode('ascii').splitlines():
            if not line or line.startswith(' '):continue
            f=line.split()
            if f[0] not in targets:continue
            count=int(f[2]); p=int(f[3]); offsets=f[6+p:]
            if f[1]!=pos or len(offsets)!=count or len(set(offsets))!=count or int(f[4+p])!=count:
                raise ValueError('invalid index row')
            key=(f[0],pos)
            if key in index:raise ValueError('duplicate lemma/POS')
            index[key]=[(pos,int(offset),line_at(files['data.'+coll],int(offset),f[0],pos)) for offset in offsets]
    receipts=[]
    for item,r in rows:
        lemma=word_key(r['word'])
        candidates=sorted(index.get((lemma,'n'),[])+index.get((lemma,'v'),[]))
        c=[{'pos':p,'offset':o,'gloss_sha256':sha(g.encode('ascii')),'definition_sha256':sha(g.split('"',1)[0].rstrip(' ;').encode('ascii'))} for p,o,g in candidates]
        exposure=[]
        for field in ('sentence1','sentence2'):
            t=tokens(r[field]); counts={k:0 for k in ('quoted','full','definition')}
            for p,o,g in candidates:
                counts['quoted']+=any(tokens(q)==t for q in re.findall(r'"([^"]*)"',g))
                counts['full']+=contains(tokens(g),t)
                counts['definition']+=contains(tokens(g.split('"',1)[0].rstrip(' ;')),t)
            exposure.append(counts)
        receipts.append(dict(row=item['row'],pair_sha256=item['pair_sha256'],group_sha256=item['group_sha256'],lemma_sha256=sha(lemma.encode()),status='inventory' if candidates else 'hold_missing',candidates=c,exposure=exposure))
    receipts.sort(key=lambda r:r['row'])
    return {'source_sha256':SOURCE,'archive_sha256':ARCHIVE,'members':{k:{'bytes':len(v),'sha256':sha(v)} for k,v in files.items()},'receipts':receipts}

if __name__=='__main__':
    result=build(Path(sys.argv[1]),Path(sys.argv[2]),'--reverse' in sys.argv)
    Path(sys.argv[3]).write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
