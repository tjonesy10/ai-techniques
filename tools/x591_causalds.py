"""Pinned public payload acquisition. No exam, tasks, table or grade file reads."""
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

REV = 'b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2'
SEED = 'X591-causalds-2026-12-31:'
MAIN = 'data/benchmark/main/scenes/'
PATTERN = re.compile(r'(?:data/benchmark/main|data/ablations/[^/]+)/scenes/([^/]+)/(.+)')
ALLOWED = {'story.md', 'schema.json'}

def sha(b):return hashlib.sha256(b).hexdigest()

def strict_json(b):
    def pairs(seq):
        result={}
        for k,v in seq:
            if k in result:raise ValueError('duplicate JSON key')
            result[k]=v
        return result
    return json.loads(b,object_pairs_hook=pairs)

def project(tree):
    if tree['sha']!=REV or tree['truncated']:raise ValueError('unexpected revision or partial tree')
    out=[]
    for x in tree['tree']:
        p=x['path'];m=PATTERN.fullmatch(p)
        if x['type']!='blob' or not m:continue
        if p.rsplit('/',1)[1] not in {'story.md','schema.json','data.parquet'}:continue
        scene=m.group(1)
        if not re.fullmatch(r'(?:bundle\d+__)?scene_\d{6}|obsabl_\d{5}',scene):raise ValueError('unexpected scene')
        out.append({'path':p,'sha':x['sha'],'size':x['size']})
    if len({x['path'] for x in out})!=len(out):raise ValueError('duplicate path')
    return sorted(out,key=lambda x:x['path'])

def split(rows):
    main={r['path'].split('/')[4] for r in rows if r['path'].startswith(MAIN)}
    if len(main)!=100:raise ValueError('unexpected main count')
    components={i:{i} for i in main}; index={}; exposed=set()
    for r in rows:
        name=r['path'].split('/')[4]
        sid=name.rsplit('__',1)[-1]
        if r['path'].rsplit('/',1)[1] in {'story.md','data.parquet'}:
            index.setdefault(r['sha'],[]).append((sid,r['path'].startswith(MAIN)))
        if not r['path'].startswith(MAIN) and sid in main:exposed.add(sid)
    for values in index.values():
        m={s for s,ismain in values if ismain}
        if any(not ismain for _,ismain in values):exposed.update(m)
        merged=set.union(*(components[s] for s in m)) if m else set()
        for s in merged:components[s]=merged
    groups=sorted({tuple(sorted(s)) for s in components.values()})
    eligible=[g for g in groups if not set(g)&exposed]
    eligible.sort(key=lambda g:sha((SEED+','.join(g)).encode()))
    if len(eligible)<32:raise ValueError('too few groups')
    return [{'ids':list(g),'cohort':('quarantine' if set(g)&exposed else 'qualification' if g in eligible[:12] else 'reserve' if g in eligible[12:32] else 'unassigned')} for g in groups]

def expected(rows,groups):
    ids={i for g in groups if g['cohort']=='qualification' for i in g['ids']}
    if len(ids)!=12:raise ValueError('qualification not singleton')
    result=[r for r in rows if r['path'].startswith(MAIN) and r['path'].split('/')[4] in ids and r['path'].rsplit('/',1)[1] in ALLOWED]
    if len(result)!=24:raise ValueError('missing public source inputs')
    return sorted(result,key=lambda x:x['path'])

def receipt(row,data):
    path=row['path'];m=re.fullmatch(MAIN+r'scene_\d{6}/(?:story\.md|variants/(?:clean|proxy|proxy_hard)/schema\.json)',path)
    if not m:raise ValueError('forbidden payload')
    if len(data)!=row['size'] or hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=row['sha']:
        raise ValueError('blob mismatch')
    shape=None
    if path.endswith('schema.json'):
        v=strict_json(data)
        if not isinstance(v,dict) or not v or not any(isinstance(x,(dict,list)) and x for x in v.values()):
            raise ValueError('not structured schema')
        shape={k:type(v).__name__ for k,v in v.items()}
    elif not data.decode('utf-8').strip():raise ValueError('empty story')
    return {**row,'sha256':sha(data),'shape':shape}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError('unexpected redirect')

def acquire(tree,folder):
    rows=project(tree); groups=split(rows)
    wanted=expected(rows,groups)
    folder.mkdir(parents=True,exist_ok=True)
    receipts=[]
    for i,r in enumerate(wanted):
        target=folder/f'{i:02d}.blob'
        if target.exists():data=target.read_bytes()
        else:
            u='https://raw.githubusercontent.com/andleb/CausalDS/'+REV+'/'+r['path']
            # Fixed public host, immutable path. Never follow a redirected host.
            with urllib.request.build_opener(NoRedirect()).open(u,timeout=15) as response:
                if response.geturl()!=u:raise ValueError('unexpected redirect')
                data=response.read(r['size']+1)
            receipt(r,data)
            target.write_bytes(data)
        receipts.append(receipt(r,data))
    return {'revision':REV,'rows':rows,'groups':groups,'receipts':receipts}

if __name__=='__main__':
    tree=strict_json(Path(sys.argv[1]).read_bytes())
    print(json.dumps(acquire(tree,Path(sys.argv[2])),sort_keys=True,indent=2))
