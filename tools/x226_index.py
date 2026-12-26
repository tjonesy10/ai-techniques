"""Immutable authenticated block reader. Source identity is pinned externally."""
import json,pathlib,sys,time
from tools.x218_prepare import blob,sha
BLOCK=64
def prepare(source,manifest,out):
    t=time.perf_counter();m=json.loads(manifest.read_text());raw=source.read_bytes();assert sha(raw)==m['fixture_hashes']['visible.json']
    rows=json.loads(raw);out.mkdir(parents=True,exist_ok=False);index=[];offset=0
    with (out/'blocks.bin').open('wb') as f:
        for start in range(0,len(rows),BLOCK):
            encoded=blob(rows[start:start+BLOCK]);f.write(encoded)
            index.append({'first':start,'count':len(rows[start:start+BLOCK]),'offset':offset,'length':len(encoded),'sha256':sha(encoded)})
            offset+=len(encoded)
    idx=blob({'source_sha256':sha(raw),'count':len(rows),'block_size':BLOCK,'blocks':index})+b'\n'
    (out/'index.json').write_bytes(idx)
    (out/'prepare.json').write_text(json.dumps({'source_bytes':len(raw),'block_bytes':offset,'index_bytes':len(idx),'index_sha256':sha(idx),'wall_s':time.perf_counter()-t},indent=2)+'\n')
def parse_index(raw,index_sha,source_sha):
    if sha(raw)!=index_sha:raise ValueError('index digest')
    d=json.loads(raw)
    if set(d)!={'source_sha256','count','block_size','blocks'} or d['source_sha256']!=source_sha or d['block_size']!=BLOCK:raise ValueError('index binding')
    start=off=0
    for b in d['blocks']:
        if set(b)!={'first','count','offset','length','sha256'} or b['first']!=start or b['offset']!=off or b['count']!=min(BLOCK,d['count']-start) or b['length']<=0 or len(b['sha256'])!=64:raise ValueError('index range')
        start+=b['count'];off+=b['length']
    if start!=d['count']:raise ValueError('count')
    return d
def read_block(f,b):
    f.seek(b['offset']);raw=f.read(b['length'])
    if len(raw)!=b['length'] or sha(raw)!=b['sha256']:raise ValueError('block digest')
    rows=json.loads(raw)
    if not isinstance(rows,list) or len(rows)!=b['count']:raise ValueError('block row count')
    return rows,len(raw)
def cursor_blocks(d,cursor):
    if type(cursor)!=int or not 0<=cursor<=d['count']:raise ValueError('cursor range')
    return [] if cursor==d['count'] else d['blocks'][cursor//BLOCK:]
if __name__=='__main__':prepare(*map(pathlib.Path,sys.argv[1:]))
