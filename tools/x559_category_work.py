"""New pinned category workload; fixture responses are not inferred intent."""
import argparse,collections,hashlib,json,re,resource,subprocess,sys,time
from pathlib import Path
from runtime import schema_category_worker as worker, cross_service_dependency as dep
from runtime.persistent_worker import hash_of
from tools.x558_schema_work import approval,KEY
P=Path(__file__).resolve().parents[1]/'docs/schema-category-clarification-protocol.md'
def load(root):
    groups={};rows=[]
    for name,dig in re.findall(r'^- (\S+) ([a-f0-9]{40})$',P.read_text(),re.M):
        raw=(root/name).read_bytes()
        assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==dig
        if name=='LICENSE':continue
        key=name[:-5]
        for i,g in enumerate(json.loads(raw)['tests']):
            s=g['schema']
            if not worker.eligible_schema(s) or set(s)!={key}:continue
            slot=f'{key}:{i}';groups[slot]=(g['description'],s)
            for j,t in enumerate(g['tests']):
                if type(t['valid']) is bool:rows.append((f'{slot}:{j}',slot,t['data'],t['valid']))
    return groups,sorted(rows)
def run(root,out,reverse):
    start=time.perf_counter();c0=time.process_time()
    groups,rows=load(root);assert rows and len(groups)>5
    cats=sorted({g.split(':')[0] for g in groups})
    source_cpu=time.process_time()-c0;results={}
    for arm in ['full','two_stage','prebound']:
        wall=time.perf_counter();cpu=time.process_time();child0=resource.getrusage(resource.RUSAGE_CHILDREN)
        db=out/f'{arm}.sqlite';counts=collections.Counter();traces=[]
        for ident,gold,data,expected in (reversed(rows) if reverse else rows):
            category=gold.split(':')[0];task=arm+'/'+ident;slot=task+'/'+gold;s=groups[gold][1]
            opts=sorted(groups) if arm=='full' else worker.menu(groups,category)
            prelim=cats if arm=='two_stage' else []
            counts['choices']+=len(opts)+1+(len(prelim)+1 if prelim else 0)
            counts['rounds']+=1+bool(prelim)
            for g,(_,schema) in groups.items():dep.install(db,task+'/'+g,1,hash_of(schema))
            def pub(rev,source=slot,sc=s,ins=data):return worker.publish(db,task,rev,source,sc,ins,KEY)
            assert pub(1)==('held',None)
            assert worker.menu(groups,None)==[] and worker.menu(groups,'unlisted')==[]
            # Build offer explicitly before signing so out-of-category attempts are testable.
            target='schema-report:'+hash_of(data)
            offered=dep.offer(db,task,1,target,'refresh',[[task+'/'+g,1,hash_of(groups[g][1])] for g in opts])
            extra=0
            if arm!='full':
                outside=next(g for g in sorted(groups) if g.split(':')[0]!=category)
                b=dict(task=task,rev=1,mode='refresh',source=task+'/'+outside,source_rev=1,value=hash_of(groups[outside][1]),source_epoch=1,target_epoch=1,offer=offered,target=target)
                assert dep.approve(db,b,dep.sign(b,KEY),KEY)=='held'
                assert pub(1)==('held',None)
                # Wrong category is advisory only, and cannot select the gold group.
                assert gold not in worker.menu(groups,outside.split(':')[0])
                extra=2
            assert approval(db,task,1,gold,1,s,data,opts,groups,1)
            sibling=next(g for g in sorted(groups) if g!=gold)
            assert pub(1,task+'/'+sibling,groups[sibling][1])==('held',None)
            assert pub(1,ins={'__x559_mutated_instance__':ident})==('held',None)
            crash='before' if ident==rows[0][0] else 'after' if ident==rows[1][0] else None
            if crash:
                p=subprocess.run([sys.executable,'-m','tools.x559_category_work','--child',json.dumps([str(db),task,1,slot,s,data,crash])],capture_output=True)
                assert p.returncode==(77 if crash=='before' else 93),p.stderr
                counts['exits']+=1
            st,r=pub(1);assert st==('reuse' if crash=='after' else 'publish') and r['valid']==expected
            assert pub(1)==('reuse',r)
            dep.grant(db,'target:'+task,False);assert pub(1)==('held',None)
            epoch=dep.grant(db,'target:'+task,True);assert pub(1)==('held',None)
            assert approval(db,task,2,gold,1,s,data,opts,groups,epoch)
            st,r2=pub(2);assert st=='publish' and r2['valid']==expected
            dep.install(db,slot,2,hash_of(s));assert pub(2)==('held',None)
            assert approval(db,task,3,gold,2,s,data,opts,groups,epoch)
            st,r3=pub(3);assert st=='publish' and r3['valid']==expected
            assert pub(3)==('reuse',r3)
            holds=6+extra
            counts['held_controls']+=holds;counts['correct']+=1
            counts['maintenance_rounds']+=2;counts['maintenance_choices']+=2*(len(opts)+1)
            traces.append(dict(id=ident,category=category,groups=opts,categories=prelim,receipts=[r,r2,r3],exit=crash,holds=holds))
        child=resource.getrusage(resource.RUSAGE_CHILDREN)
        spent=time.process_time()-cpu+child.ru_utime+child.ru_stime-child0.ru_utime-child0.ru_stime+source_cpu
        results[arm]=dict(counters=dict(counts),cpu=spent,wall=time.perf_counter()-wall,db_bytes=db.stat().st_size,traces=sorted(traces,key=lambda x:x['id']))
        db.unlink()
    return dict(groups=len(groups),rows=len(rows),arms=results,source_cpu=source_cpu,total_wall=time.perf_counter()-start,combined_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',nargs='?',type=Path);p.add_argument('out',nargs='?',type=Path);p.add_argument('--reverse',action='store_true');p.add_argument('--child');a=p.parse_args()
    if a.child:
        db,t,r,slot,s,d,crash=json.loads(a.child)
        worker.publish(db,t,r,slot,s,d,KEY,crash);sys.exit(1)
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'trace.json').write_text(json.dumps(run(a.root,a.out,a.reverse),separators=(',',':'))+'\n')
