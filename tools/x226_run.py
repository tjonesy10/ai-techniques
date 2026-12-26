"""Indexed X225 worker; same per-input transaction and reducer."""
import json,os,pathlib,resource,sys,time
from tools.x218_prepare import blob,sha
from tools.x225_run import connect,initialize,cache,die,persist,outbox_rows,choose,export
from tools.x224_run import accept,reducer
from tools.x216_run import process
from tools.x226_index import parse_index,read_block,cursor_blocks
def trace(fd,kind,size):os.write(fd,blob([kind,size])+b'\n')
def worker(prep,idxdir,path,m,target,tracepath):
    fd=os.open(tracepath,os.O_WRONLY|os.O_CREAT|os.O_APPEND,0o600)
    raw=(idxdir/'index.json').read_bytes();trace(fd,'index',len(raw));d=parse_index(raw,m['index_sha256'],m['fixture_hashes']['visible.json'])
    raw=(prep/'fixture-keys.json').read_bytes();trace(fd,'keys',len(raw));assert sha(raw)==m['fixture_hashes']['fixture-keys.json'];keys={k:bytes.fromhex(v) for k,v in json.loads(raw).items()}
    c=connect(path);meta=c.execute('SELECT source,cursor FROM meta WHERE id=1').fetchone()
    assert meta[0]==m['fixture_hashes']['visible.json'] and c.execute('SELECT digest FROM index_binding').fetchone()[0]==m['index_sha256']
    cursor=meta[1];seed=None
    with (idxdir/'blocks.bin').open('rb') as f:
        for block in cursor_blocks(d,cursor):
            items,n=read_block(f,block);trace(fd,'block',n)
            for i,item in enumerate(items,block['first']):
                if i<cursor:continue
                row=item['row'];current=row['seed']
                if current!=seed:seed=current;cases,roots,seen=cache(c,seed)
                c.execute('BEGIN IMMEDIATE');r=None;rec=None;dirty=[];n=None
                if row['class']=='report_cutoff':r=process(row,cases);dirty=list(r['followups'])
                else:
                    status=accept(item,keys,roots,cases,seen)
                    rec={'id':item['id'],'position':item['position'],'status':status,'output_index':item['position'] if status=='valid' else None,'input_sha256':sha(blob(item))}
                    if status=='valid':
                        event=item['envelope']['event'];r=reducer(row,event,cases);dirty=[event['case']];n=item['envelope']['nonce']
                die(target,i,0)
                for k in dirty:persist(c,seed,k,cases,roots)
                if n is not None:c.execute('INSERT INTO nonce VALUES(?,?,?)',(seed,n,seen[n]))
                die(target,i,1)
                if rec is not None:c.execute('INSERT INTO acceptance VALUES(?,?)',(i,blob(rec)))
                if r is not None:
                    c.execute('INSERT INTO canonical VALUES(?,?)',(item['position'],blob(r)));c.executemany('INSERT INTO outbox VALUES(?,?)',outbox_rows(item,r))
                die(target,i,2)
                c.execute('UPDATE meta SET cursor=? WHERE id=1',(i+1,));c.commit();die(target,i,3)
    c.close();os.close(fd)
def run(prep,ref,idxdir,manifest,out,mode):
    start=time.perf_counter();m=json.loads(manifest.read_text());raw=(prep/'visible.json').read_bytes();assert sha(raw)==m['fixture_hashes']['visible.json']
    for n,d in m['fixture_hashes'].items():assert sha((prep/n).read_bytes())==d
    items=json.loads(raw);labels=json.loads((prep/'labels.json').read_bytes());truthraw=(ref/'expected.json').read_bytes();assert sha(truthraw)==m['reference_sha256'];reference=json.loads(truthraw)
    cuts=choose(items,labels,reference) if mode=='crash' else []
    out.mkdir(parents=True,exist_ok=False);path=out/'state.sqlite';initialize(path,m['fixture_hashes']['visible.json'])
    c=connect(path);c.execute('CREATE TABLE index_binding(digest TEXT NOT NULL)');c.execute('INSERT INTO index_binding VALUES(?)',(m['index_sha256'],));c.close()
    count=len(items);del items,labels,reference,truthraw
    events=[];tracepath=out/'read-trace.jsonl'
    for cut in [*cuts,None]:
        target=(cut['input_index'],cut['stage']) if cut is not None else None
        pid=os.fork()
        if pid==0:
            try:worker(prep,idxdir,path,m,target,tracepath)
            except BaseException:
                import traceback;traceback.print_exc();os._exit(95)
            os._exit(0)
        _,status=os.waitpid(pid,0);assert os.WIFEXITED(status);code=os.WEXITSTATUS(status);assert code==(93 if cut else 0)
        c=connect(path);cursor=c.execute('SELECT cursor FROM meta').fetchone()[0];c.close()
        if cut:
            expect=cut['input_index']+int(cut['stage']==3);assert cursor==expect
            events.append({**cut,'exit_code':code,'observed_cursor':cursor,'expected_cursor':expect})
        else:assert cursor==count
        assert time.perf_counter()-start<120
    final=export(path,out);reads={'index':0,'block':0,'keys':0};calls={k:0 for k in reads}
    for line in tracepath.read_bytes().splitlines():
        k,n=json.loads(line);reads[k]+=n;calls[k]+=1
    (out/'crashes.json').write_bytes(blob(events)+b'\n')
    (out/'timing.json').write_text(json.dumps({'mode':mode,'wall_s':time.perf_counter()-start,'peak_parent_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'peak_child_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'worker_starts':len(cuts)+1,'worker_source_bytes':reads['index']+reads['block'],'read_bytes':reads,'read_calls':calls,'harness_source_bytes':len(raw),'closed_db_bytes':path.stat().st_size,'final_cursor':final[1],'source_sha256':final[0]},indent=2)+'\n')
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:6]),sys.argv[6])
