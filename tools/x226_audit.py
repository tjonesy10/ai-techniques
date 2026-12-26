"""Independent block reconstruction and matched X225 output census."""
import copy,io,json,pathlib,sys,sqlite3
from tools.x218_prepare import blob,sha
from tools.x226_index import parse_index,read_block,cursor_blocks
def prepare_check(source,idxdir,manifest):
    m=json.loads(manifest.read_bytes());raw=(idxdir/'index.json').read_bytes();index=json.loads(raw);source_raw=source.read_bytes();assert sha(source_raw)==m['fixture_hashes']['visible.json']
    rows=[]
    with (idxdir/'blocks.bin').open('rb') as f:
        for b in index['blocks']:
            assert f.tell()==b['offset'];data=f.read(b['length']);assert sha(data)==b['sha256'];chunk=json.loads(data);assert len(rows)==b['first'] and len(chunk)==b['count'];rows.extend(chunk)
        assert f.read(1)==b''
    assert blob(rows)+b'\n'==source_raw
    return sha(raw),len(rows)
def run(prep,idxdir,manifest,baselineclean,baselinecrash,clean,crash,out):
    m=json.loads(manifest.read_bytes());idx,count=prepare_check(prep/'visible.json',idxdir,manifest);assert idx==m['index_sha256']
    raw=(idxdir/'index.json').read_bytes();d=parse_index(raw,idx,m['fixture_hashes']['visible.json']);blocks=(idxdir/'blocks.bin').read_bytes()
    ctr=[]
    def reject(f,*args):
        try:f(*args);return False
        except (ValueError,AssertionError,KeyError,TypeError):return True
    changed=bytearray(raw);changed[10]^=1;ctr.append(reject(parse_index,bytes(changed),idx,d['source_sha256']))
    changed=bytearray(blocks);changed[0]^=1;ctr.append(reject(read_block,io.BytesIO(bytes(changed)),d['blocks'][0]))
    ctr.append(reject(read_block,io.BytesIO(blocks[:d['blocks'][0]['length']-1]),d['blocks'][0]))
    n=d['blocks'][0]['length'];b2=d['blocks'][1];swapped=blocks[b2['offset']:b2['offset']+b2['length']];ctr.append(reject(read_block,io.BytesIO(swapped),d['blocks'][0]))
    ctr.append(reject(parse_index,raw,idx,'0'*64));ctr.append(reject(cursor_blocks,d,count+1))
    files=['receipts','acceptance','states','nonces','outbox','crashes'];exact={}
    for name,a,b in [('clean',baselineclean,clean),('crash',baselinecrash,crash)]:
        exact[name]=all((a/(f+'.json')).read_bytes()==(b/(f+'.json')).read_bytes() for f in files)
    timing={k:json.loads((p/'timing.json').read_bytes()) for k,p in [('baseline_clean',baselineclean),('baseline_crash',baselinecrash),('indexed_clean',clean),('indexed_crash',crash)]}
    # Count actual traced read calls and bytes; index must be read once per process, no full source in worker.
    trace_ok=True
    for p in (clean,crash):
        t=json.loads((p/'timing.json').read_bytes());reads=[json.loads(l) for l in (p/'read-trace.jsonl').read_bytes().splitlines()]
        trace_ok &= sum(n for k,n in reads if k in ('block','index'))==t['worker_source_bytes'] and sum(k=='index' for k,n in reads)==t['worker_starts']
        db=sqlite3.connect(p/'state.sqlite');trace_ok &= db.execute('SELECT digest FROM index_binding').fetchone()[0]==idx and db.execute('SELECT cursor FROM meta').fetchone()[0]==count;db.close()
    red=1-timing['indexed_crash']['worker_source_bytes']/timing['baseline_crash']['worker_source_bytes'];wall=1-timing['indexed_crash']['wall_s']/timing['baseline_crash']['wall_s']
    gates={'outputs':all(exact.values()),'integrity':all(ctr) and trace_ok,'source_reduction':red>=.85}
    result={'gates':gates,'gate_pass':all(gates.values()),'rows':count,'blocks':len(d['blocks']),'exact':exact,'controls_rejected':sum(ctr),'crash_source_reduction':red,'crash_wall_reduction':wall,'timing':timing,'setup':json.loads((idxdir/'prepare.json').read_bytes())}
    out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
