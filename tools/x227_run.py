"""Grouped indexed transactions with explicit postcommit receipt observation."""
import json,os,pathlib,resource,sys,time
from tools.x218_prepare import blob,sha
from tools.x225_run import connect,initialize,cache,die,persist,outbox_rows,choose,export
from tools.x224_run import accept,reducer
from tools.x216_run import process
from tools.x226_index import parse_index,read_block,cursor_blocks
from tools.x226_run import trace
def ack_parse(path,k):
    end=0
    if not path.exists():return end
    for line in path.read_bytes().splitlines():
        x=json.loads(line);assert x['start']==end and 0<x['end']-end<=k and x['durable_cursor']==x['end'] and x['kind'] in ('normal','recovered');end=x['end']
    return end
def ack(fd,start,end,kind,k,c):
    cursor=c.execute('SELECT cursor FROM meta WHERE id=1').fetchone()[0]
    assert end==cursor and 0<end-start<=k
    os.write(fd,blob({'start':start,'end':end,'kind':kind,'durable_cursor':cursor})+b'\n')
def worker(prep,idxdir,path,m,target,tracepath,ackpath,k):
    fd=os.open(tracepath,os.O_WRONLY|os.O_CREAT|os.O_APPEND,0o600)
    raw=(idxdir/'index.json').read_bytes();trace(fd,'index',len(raw));d=parse_index(raw,m['index_sha256'],m['fixture_hashes']['visible.json'])
    raw=(prep/'fixture-keys.json').read_bytes();trace(fd,'keys',len(raw));assert sha(raw)==m['fixture_hashes']['fixture-keys.json'];keys={a:bytes.fromhex(v) for a,v in json.loads(raw).items()}
    c=connect(path);meta=c.execute('SELECT source,cursor FROM meta WHERE id=1').fetchone();assert meta[0]==m['fixture_hashes']['visible.json'] and c.execute('SELECT digest FROM index_binding').fetchone()[0]==m['index_sha256']
    cursor=meta[1];last=ack_parse(ackpath,k);assert last<=cursor
    af=os.open(ackpath,os.O_WRONLY|os.O_CREAT|os.O_APPEND,0o600)
    if last<cursor:ack(af,last,cursor,'recovered',k,c)
    seed=None;group_start=cursor
    with (idxdir/'blocks.bin').open('rb') as f:
        for block in cursor_blocks(d,cursor):
            items,n=read_block(f,block);trace(fd,'block',n)
            for i,item in enumerate(items,block['first']):
                if i<cursor:continue
                row=item['row'];current=row['seed']
                if i==group_start:c.execute('BEGIN IMMEDIATE')
                if current!=seed:seed=current;cases,roots,seen=cache(c,seed)
                r=None;rec=None;dirty=[];n=None
                if row['class']=='report_cutoff':r=process(row,cases);dirty=list(r['followups'])
                else:
                    status=accept(item,keys,roots,cases,seen);rec={'id':item['id'],'position':item['position'],'status':status,'output_index':item['position'] if status=='valid' else None,'input_sha256':sha(blob(item))}
                    if status=='valid':
                        event=item['envelope']['event'];r=reducer(row,event,cases);dirty=[event['case']];n=item['envelope']['nonce']
                die(target,i,0)
                for key in dirty:persist(c,seed,key,cases,roots)
                if n is not None:c.execute('INSERT INTO nonce VALUES(?,?,?)',(seed,n,seen[n]))
                die(target,i,1)
                if rec is not None:c.execute('INSERT INTO acceptance VALUES(?,?)',(i,blob(rec)))
                if r is not None:
                    c.execute('INSERT INTO canonical VALUES(?,?)',(item['position'],blob(r)));c.executemany('INSERT INTO outbox VALUES(?,?)',outbox_rows(item,r))
                die(target,i,2)
                forced=(target==(i,3))
                if i+1-group_start==k or i+1==d['count'] or forced:
                    c.execute('UPDATE meta SET cursor=? WHERE id=1',(i+1,));c.commit()
                    die(target,i,3)
                    ack(af,group_start,i+1,'normal',k,c);group_start=i+1
    c.close();os.close(fd);os.close(af)
def run(prep,ref,idxdir,manifest,out,mode,k):
    start=time.perf_counter();m=json.loads(manifest.read_text());raw=(prep/'visible.json').read_bytes();assert sha(raw)==m['fixture_hashes']['visible.json']
    for n,d in m['fixture_hashes'].items():assert sha((prep/n).read_bytes())==d
    items=json.loads(raw);labels=json.loads((prep/'labels.json').read_bytes());truthraw=(ref/'expected.json').read_bytes();assert sha(truthraw)==m['reference_sha256'];reference=json.loads(truthraw)
    cuts=choose(items,labels,reference) if mode=='crash' else [];count=len(items);del items,labels,reference,truthraw
    out.mkdir(parents=True,exist_ok=False);path=out/'state.sqlite';initialize(path,m['fixture_hashes']['visible.json'])
    c=connect(path);c.execute('CREATE TABLE index_binding(digest TEXT NOT NULL)');c.execute('INSERT INTO index_binding VALUES(?)',(m['index_sha256'],));c.close()
    events=[];tracepath=out/'read-trace.jsonl';ackpath=out/'ack-trace.jsonl';cursor=0;attempts=0
    for cut in [*cuts,None]:
        target=(cut['input_index'],cut['stage']) if cut is not None else None;resume=cursor
        pid=os.fork()
        if pid==0:
            try:worker(prep,idxdir,path,m,target,tracepath,ackpath,k)
            except BaseException:
                import traceback;traceback.print_exc();os._exit(95)
            os._exit(0)
        _,status=os.waitpid(pid,0);assert os.WIFEXITED(status);code=os.WEXITSTATUS(status);assert code==(93 if cut else 0)
        c=connect(path);cursor=c.execute('SELECT cursor FROM meta').fetchone()[0];c.close()
        observed_ack=ack_parse(ackpath,k)
        if cut:
            i,stage=target;attempts+=i-resume+1;expected= i+1 if stage==3 else resume+((i-resume)//k)*k;assert cursor==expected
            if stage==3:assert observed_ack<cursor and cursor-observed_ack<=k
            else:assert observed_ack==cursor
            events.append({**cut,'exit_code':code,'resume_cursor':resume,'observed_cursor':cursor,'expected_cursor':expected,'ack_at_exit':observed_ack,'replayed_inputs':i+1-cursor,'forced_partial_flush':stage==3 and (i+1-resume)%k!=0})
        else:assert cursor==count and observed_ack==count;attempts+=count-resume
        assert time.perf_counter()-start<120
    final=export(path,out);reads={'index':0,'block':0,'keys':0};calls={x:0 for x in reads}
    for l in tracepath.read_bytes().splitlines():
        x,n=json.loads(l);reads[x]+=n;calls[x]+=1
    acknowledgements=[json.loads(l) for l in ackpath.read_bytes().splitlines()];assert ack_parse(ackpath,k)==count
    (out/'crashes.json').write_bytes(blob(events)+b'\n')
    metrics={'mode':mode,'batch':k,'wall_s':time.perf_counter()-start,'peak_parent_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'peak_child_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'worker_starts':len(cuts)+1,'worker_source_bytes':reads['index']+reads['block'],'read_bytes':reads,'read_calls':calls,'harness_source_bytes':len(raw),'closed_db_bytes':path.stat().st_size,'final_cursor':final[1],'source_sha256':final[0],'attempts':attempts,'replayed_inputs':attempts-count,'max_crash_replay':max((e['replayed_inputs'] for e in events),default=0),'ack_ranges':len(acknowledgements),'recovered_ack_ranges':sum(x['kind']=='recovered' for x in acknowledgements),'max_ack_range':max(x['end']-x['start'] for x in acknowledgements),'forced_partial_flushes':sum(x['forced_partial_flush'] for x in events)}
    (out/'timing.json').write_text(json.dumps(metrics,indent=2)+'\n')
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:6]),sys.argv[6],int(sys.argv[7]))
