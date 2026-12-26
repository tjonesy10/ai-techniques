"""Real proposer/reviewer process groups with explicit recovery at local DB boundaries."""
import argparse,collections,copy,hashlib,json,lzma,os,pathlib,resource,subprocess,sys,tempfile,time
from claim_expression import load_points
from research_task_board import ResearchTaskBoard
from research_worker_queue import WorkerQueue
ROOT=pathlib.Path(__file__).resolve().parents[1];RUN=ROOT/'runs/X168-dev-001'
def read(p):return json.loads(p.read_text())
def dump(p,o):p.write_text(json.dumps(o,indent=2,sort_keys=True)+'\n')
def input_files():
    return load_points(ROOT/'runs/X163-dev-001/source.jsonl'),read(ROOT/'runs/X163-dev-001/plan.json'),read(ROOT/'runs/X164-dev-001/mutations.json')
def make_plan(points,qs,mut):
    upserts=[]
    for e in mut[1]+mut[2]:
        if e['action']=='cost':
            p=copy.deepcopy(points[e['id']]);p['cost_value']=p['cost_value']*1.25+.001;upserts.append(p)
        elif e['action']=='add':upserts.append(e['row'])
        else:raise ValueError(e)
    edited={p['id'] for p in upserts}
    direct=[q for q in qs if q['category']=='direct' and not edited.intersection(q['expected']['point_ids'])]
    direct.sort(key=lambda q:hashlib.sha256(('fault'+q['id']).encode()).digest())
    assert len(direct)>=2
    dump(RUN/'plan.json',dict(upserts=upserts,faults=dict(proposer=direct[0]['id'],reviewer=direct[1]['id'])))
def worker(path,role,owner,initial):
    board=ResearchTaskBoard(path);queue=WorkerQueue(board)
    while True:
        task=queue.claim(role,owner)
        if task is None:
            if initial or queue.done():break
            time.sleep(.004);continue
        id,prepared=task
        if role=='proposer':
            if queue.fault(role,id):os._exit(81)
            result=board.prepare(id)
        else:
            result=board.publish(prepared)
            if result['status']=='PUBLISHED' and queue.fault(role,id):os._exit(82)
        queue.complete(role,owner,id,result)
    board.close()
def run(points,questions,plan,width):
    start=time.perf_counter();crashes=[];stats={}
    with tempfile.TemporaryDirectory(prefix='x168-') as d:
        path=pathlib.Path(d)/'board.sqlite'
        board=ResearchTaskBoard(path);board.db.execute('PRAGMA journal_mode=WAL')
        board.db.execute('BEGIN IMMEDIATE')
        board.db.executemany('INSERT INTO source VALUES (?,?)',[(i,json.dumps(p,sort_keys=True)) for i,p in points.items()]);board.db.commit()
        queue=WorkerQueue(board);queue.setup(questions,plan['faults']);board.close()
        counter=0
        def phase(initial):
            nonlocal counter
            b=ResearchTaskBoard(path);q=WorkerQueue(b);active={};started=time.perf_counter()
            def launch(role):
                nonlocal counter
                counter+=1;owner=f'{role}-{counter:03}'
                args=[sys.executable,__file__,'--worker',str(path),role,owner,'1' if initial else '0']
                active[owner]=(role,subprocess.Popen(args))
            for role in ('proposer',) if initial else ('proposer','reviewer'):
                for _ in range(width):launch(role)
            try:
                while active:
                    if time.perf_counter()-started>140:raise TimeoutError('phase overrun')
                    for owner,(role,proc) in list(active.items()):
                        code=proc.poll()
                        if code is None:continue
                        del active[owner]
                        if code in (81,82):
                            recovered=q.recover_exited(owner);crashes.append(dict(role=role,owner=owner,exitcode=code,recovered=recovered))
                            assert recovered==1 and code==(81 if role=='proposer' else 82)
                            launch(role)
                        elif code!=0:raise RuntimeError(f'{owner} exited {code}')
                    time.sleep(.004)
                counts=q.stage_counts()
                assert counts==({'prepared':len(questions)} if initial else {'complete':len(questions)}),counts
            finally:
                for _,proc in active.values():proc.terminate();proc.wait()
                b.close()
            return time.perf_counter()-started
        stats['initial_s']=phase(True)
        b=ResearchTaskBoard(path);b.change(plan['upserts'],[]);before=b.db.execute('SELECT COUNT(*) FROM publication').fetchone()[0];assert before==0;b.close()
        stats['recovery_s']=phase(False)
        b=ResearchTaskBoard(path);q=WorkerQueue(b)
        rows=[]
        for id,stage,owner,prepared,result in b.db.execute('SELECT id,stage,owner,prepared,result FROM queue ORDER BY id'):
            prep=b.db.execute('SELECT goal,version,dependency,payload FROM prepared WHERE id=?',(prepared,)).fetchone()
            prem=dict(id=prepared,goal=prep[0],version=prep[1],dependency=prep[2],output=json.loads(prep[3]))
            view=b.current(id)
            rows.append(dict(id=id,stage=stage,owner=owner,prepared=prem,result=json.loads(result),view=view))
        events=[dict(seq=s,id=i,oldstage=o,newstage=n,owner=w,reason=r) for s,i,o,n,w,r in b.db.execute('SELECT seq,task,oldstage,newstage,owner,reason FROM events ORDER BY seq')]
        publications=[dict(id=i,goal=g,version=v,dependency=d,output=json.loads(p)) for i,g,v,d,p in b.db.execute('SELECT id,goal,version,dependency,payload FROM publication ORDER BY goal')]
        faults=dict(b.db.execute('SELECT role,used FROM faults'))
        stats['storage_bytes']=sum(p.stat().st_size for p in pathlib.Path(d).iterdir() if p.name.startswith('board.sqlite'))
        b.close()
    stats.update(total_s=time.perf_counter()-start,workers_launched=counter,peak_parent_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,max_reaped_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    return dict(tasks=rows,events=events,publications=publications,crashes=crashes,faults=faults),stats
def main():
    p=argparse.ArgumentParser();p.add_argument('--make-plan',action='store_true');p.add_argument('--worker',nargs=4);p.add_argument('--width',type=int,choices=(1,4));p.add_argument('--repeat',action='store_true');a=p.parse_args()
    if a.worker:
        path,role,owner,initial=a.worker;worker(path,role,owner,initial=='1');return
    points,qs,mut=input_files()
    if a.make_plan:make_plan(points,qs,mut);return
    assert a.width
    result,stats=run(points,qs,read(RUN/'plan.json'),a.width)
    name=f'w{a.width}'+('-repeat' if a.repeat else '')
    (RUN/(name+'.json.xz')).write_bytes(lzma.compress(json.dumps(result,sort_keys=True,separators=(',',':')).encode()))
    dump(RUN/(name+'-timing.json'),stats)
if __name__=='__main__':main()
