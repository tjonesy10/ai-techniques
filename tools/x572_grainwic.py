"""Label-blind pinned lexical-context exposure admission."""
import argparse
import collections
import hashlib
import json
import re
import resource
import time
import unicodedata
from pathlib import Path

PINS = {
    'coarse_grained': (1270333, '172a0403dcdb8f9d070c517ccd2fe9f8c8f1323c', 2798),
    'fine_grained': (354287, 'e4b6f1c7ba7ab703ca773564754ff4ae1a2ddb86', 1185),
}

def unique(pairs):
    d = {}
    for k,v in pairs:
        if k in d:
            raise ValueError('duplicate key')
        d[k] = v
    return d

def reject_constant(c):
    raise ValueError('nonfinite JSON')

def parse(line):
    return json.loads(line, object_pairs_hook=unique, parse_constant=reject_constant,
                      parse_float=lambda s: finite(s))

def finite(s):
    import math
    f = float(s)
    if not math.isfinite(f):
        raise ValueError('nonfinite number')
    return f

def norm(s):
    if type(s) is not str:
        raise ValueError('expected string')
    s = ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
    if not s:
        raise ValueError('empty text')
    return s

def project(config,index,row):
    if type(row) is not dict:
        raise ValueError('not object')
    try:
        w,a,b = [norm(row[k]) for k in ('word','sentence1','sentence2')]
    except KeyError as e:
        raise ValueError('missing field') from e
    if config == 'coarse_grained':
        raw = row.get('target_index')
        if type(raw) is not str or not re.fullmatch(r'[0-9]+-[0-9]+',raw):
            raise ValueError('invalid offset format')
        for pos,k in zip(map(int,raw.split('-')),('sentence1','sentence2')):
            toks = row[k].split()
            if pos>=len(toks) or norm(toks[pos]) != w:
                raise ValueError('invalid target offset')
    key = json.dumps([w,*sorted([a,b])],ensure_ascii=False,separators=(',',':'))
    return {'source':config,'row':index,'word':w,'contexts':[a,b],'key':key}

def decode(root,reverse=False):
    manifest={}; projected=[]; excluded=[]
    for c,(length,oid,count) in PINS.items():
        raw=(root/c/'test.jsonl').read_bytes()
        actual=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
        if len(raw)!=length or actual!=oid:
            raise ValueError('source pin mismatch')
        lines=raw.decode('utf-8',errors='strict').splitlines()
        if len(lines)!=count:
            raise ValueError('count mismatch')
        manifest[c]={'bytes':length,'git_blob':actual,'sha256':hashlib.sha256(raw).hexdigest(),'rows':len(lines)}
        rows=[(i,parse(line)) for i,line in enumerate(lines)]
        for i,row in reversed(rows) if reverse else rows:
            try:
                projected.append(project(c,i,row))
            except ValueError as e:
                excluded.append([c,i,str(e)])
    return manifest,projected,sorted(excluded)

def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()

def summarize(manifest,rows,excluded):
    # Deduplicate globally by pair, keeping first source-order identity.
    seen=set(); unique_rows=[]; duplicates=[]
    for r in sorted(rows,key=lambda x:(x['source'],x['row'])):
        ident = r['key']
        if ident in seen:
            duplicates.append([r['source'],r['row'],sha(r['key'])])
            continue
        seen.add(ident);unique_rows.append(r)
    rows=unique_rows
    def components(rs):
        parent=list(range(len(rs)));first={}
        def find(x):
            while parent[x]!=x:
                parent[x]=parent[parent[x]];x=parent[x]
            return x
        for i,r in enumerate(rs):
            for k in [('word',r['word']),*[('text',t) for t in r['contexts']]]:
                if k in first:parent[find(i)]=find(first[k])
                else:first[k]=i
        groups=collections.defaultdict(list)
        for i,r in enumerate(rs):groups[find(i)].append(r)
        return list(groups.values())
    def stats(rs,gs):
        hashes=lambda g: sorted([r['source'],r['row'],sha(r['key'])] for r in g)
        groups=sorted(hashes(g) for g in gs)
        l=collections.Counter(len(g) for g in gs)
        train=sum(int(sha(r['key']),16)%2==0 for r in rs)
        exposed=sum(sum(int(sha(r['key']),16)%2==1 for r in g) for g in gs
                    if any(int(sha(r['key']),16)%2==0 for r in g))
        return {'rows':len(rs),'words':len({r['word'] for r in rs}),'groups':len(gs),
                'size_histogram':dict(sorted(l.items())),'component_sha256':sha(json.dumps(groups,separators=(',',':'))),
                'parity_train':train,'parity_test':len(rs)-train,'test_shared_component':exposed}
    groups=components(rows)
    per={c:stats(rs:= [r for r in rows if r['source']==c],components(rs)) for c in PINS}
    ordered=sorted((g for g in groups if any(r['source']=='fine_grained' for r in g)),
                   key=lambda g:sha('X572-qual-'+min(r['key'] for r in g)))
    chosen=[]
    for g in ordered[:64]:
        r=min((r for r in g if r['source']=='fine_grained'),key=lambda r:r['row'])
        chosen.append({'row':r['row'],'pair_sha256':sha(r['key']),
                       'group_sha256':sha(json.dumps(sorted([r['source'],r['row'],sha(r['key'])] for r in g),separators=(',',':')))})
    return {'manifest':manifest,'excluded':excluded,'duplicates':duplicates,'all':stats(rows,groups),'per_config':per,
            'fine_components':len(ordered),'qualification':chosen[:32],'assessment':chosen[32:64]}

def controls():
    sample={'word':'cat','sentence1':'a cat','sentence2':'cat here','target_index':'1-0'}
    checks=[lambda:parse('{"a":1,"a":2}'),lambda:parse('{"a":NaN}'),lambda:parse('{"a":1e999}'),
            lambda:project('coarse_grained',0,dict(sample,target_index='2-0')),
            lambda:project('fine_grained',0,dict(sample,word=' ')),
            lambda:project('fine_grained',0,dict(sample,sentence1=42))]
    n=0
    for test in checks:
        try:test()
        except ValueError:n+=1
    return n

def main():
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('output',type=Path);p.add_argument('--reverse',action='store_true');a=p.parse_args()
    t=time.monotonic();c=time.process_time()
    m,r,e=decode(a.root,a.reverse)
    result=summarize(m,r,e)
    result['malformed_controls']=controls()
    result['timing']={'cpu_s':time.process_time()-c,'wall_s':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print({k:v for k,v in result.items() if k not in ('qualification','assessment','manifest','excluded','duplicates')})
if __name__=='__main__':main()
