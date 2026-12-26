"""Data-only metadata projection; never execute trace text."""
import gzip,hashlib,json,pathlib,sys,time,resource
from tools.x218_prepare import blob,sha
CAP=16*1024*1024
def run(source,manifest,out):
    t=time.perf_counter();m=json.loads(manifest.read_text());rows=[];stats={}
    for f in m['files']:
        p=source/f['name'];raw=p.read_bytes();assert sha(raw)==f['sha256']
        with gzip.open(p,'rb') as g:s=g.read(CAP+1)
        assert len(s)<=CAP
        d=json.loads(s);assert d['task']==f['task'];run=d['run'];started=False;count=0
        for i,e in enumerate(d['events']):
            if e['k']=='prompt' and e.get('first'):started=True
            if not started or e['k'] not in ('send','msg'):continue
            if e.get('before'):continue
            party=e.get('to','') if e['k']=='send' else e.get('who','')
            if not isinstance(party,str):party=''
            rows.append({'run':run,'position':i,'kind':e['k'],'party':party,'time':e['t'],'tool':e.get('tool',''),'source_sha256':sha(blob(e))});count+=1
        assert started and count>0
        stats[run]={'source_events':len(d['events']),'projected':count,'compressed_bytes':len(raw),'decompressed_bytes':len(s)}
    assert len(stats)==len(m['files']);out.mkdir(parents=True,exist_ok=False)
    (out/'visible.json').write_bytes(blob(rows)+b'\n')
    (out/'projection.json').write_text(json.dumps({'runs':stats,'wall_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2)+'\n')
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
