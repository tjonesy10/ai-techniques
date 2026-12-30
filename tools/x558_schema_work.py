"""Use only source data and a separate fixture reviewer; no service effects."""
import argparse,collections,hashlib,json,math,re,resource,subprocess,sys,time
from pathlib import Path
from runtime import cross_service_dependency as dep
from runtime import schema_advisory_worker as worker
from runtime.persistent_worker import hash_of
KEY=b'X558 local public fixture reviewer'
ROOT=Path(__file__).resolve().parents[1]
def pins():
    return dict(re.findall(r'^- (\S+) ([0-9a-f]{40})$',(ROOT/'docs/schema-worker-advisory-protocol.md').read_text(),re.M))
def load(root):
    groups={};rows=[]
    for fname,h in pins().items():
        raw=(root/fname).read_bytes()
        if hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=h:raise ValueError(fname)
        if fname=='LICENSE':continue
        k=Path(fname).stem
        for i,g in enumerate(json.loads(raw)['tests']):
            s=g['schema']
            if type(s) is not dict or set(s)!={k}:continue
            b=s[k]
            if (k in ('minimum','maximum') and (type(b) not in (int,float) or not math.isfinite(b))) or (k not in ('minimum','maximum') and (type(b) is not int or b<0)):continue
            name=f'{k}:{i}'
            groups[name]=(g['description'],s)
            for j,t in enumerate(g['tests']):
                if type(t['valid']) is bool:rows.append((f'{name}:{j}',name,t['description'],t['data'],t['valid']))
    return groups,sorted(rows)
def words(s):
    return re.findall(r'[a-z0-9]+',re.sub(r'([a-z])([A-Z])',r'\1 \2',s).lower())
def grams(s):
    s=' '.join(words(s));return collections.Counter(s[i:i+3] for i in range(max(0,len(s)-2)))
def rank(groups,prompt,arm):
    q=words(prompt);g=grams(prompt);result=[]
    for slot,(title,_) in groups.items():
        doc=title+' '+slot.split(':')[0]
        if arm=='word':score=len(set(q)&set(words(doc)))
        else:
            d=grams(doc);denom=math.sqrt(sum(v*v for v in d.values())*sum(v*v for v in g.values()))
            score=sum(g[k]*v for k,v in d.items())/denom if denom else 0
        result.append((-score,slot))
    return [s for _,s in sorted(result)]
def approval(path,task,rev,slot,source_rev,schema,instance,menu,groups,epoch):
    opts=[[task+'/'+s,source_rev if s==slot else 1,hash_of(groups[s][1])] for s in menu]
    target='schema-report:'+hash_of(instance)
    off=dep.offer(path,task,rev,target,'refresh',opts)
    if slot not in menu:return None
    body=dict(task=task,rev=rev,mode='refresh',source=task+'/'+slot,source_rev=source_rev,value=hash_of(schema),source_epoch=1,target_epoch=epoch,offer=off,target=target)
    assert dep.approve(path,body,dep.sign(body,KEY),KEY)=='accepted'
    return body
def run(root,out,reverse):
    c0=time.process_time();w0=time.perf_counter()
    groups,rows=load(root); assert len(groups)>=8 and rows
    source_cpu=time.process_time()-c0
    ordered=list(reversed(rows)) if reverse else rows
    results={}
    for arm in ['full','word','gram']:
        wall=time.perf_counter();cpu=time.process_time();child0=resource.getrusage(resource.RUSAGE_CHILDREN)
        db=out/f'{arm}.sqlite'
        traces=[];counter=collections.Counter()
        for ident,gold,prompt,data,expected in ordered:
            task=arm+'/'+ident;schema=groups[gold][1];slot=task+'/'+gold
            order=sorted(groups) if arm=='full' else rank(groups,prompt,arm)
            initial=order if arm=='full' else order[:2]
            counter['initial_choices']+=len(initial);counter['choices']+=len(initial);counter['rounds']+=1
            counter['top1']+=order[0]==gold;counter['top2']+=gold in order[:2]
            counter['coincident_wrong_top1']+=order[0]!=gold and worker.limited_valid(groups[order[0]][1],data)==expected
            for g,(_,s) in groups.items():dep.install(db,task+'/'+g,1,hash_of(s))
            def pub(rev,source=slot,sc=schema,ins=data):
                return worker.publish(db,task,rev,source,sc,ins,KEY)
            assert pub(1)==('held',None)
            rev=1;body=approval(db,task,rev,gold,1,schema,data,initial,groups,1)
            if body is None:
                rev+=1;counter['choices']+=len(groups);counter['rounds']+=1
                body=approval(db,task,rev,gold,1,schema,data,sorted(groups),groups,1)
            assert body
            sibling=next(g for g in sorted(groups) if g!=gold)
            assert pub(rev,task+'/'+sibling,groups[sibling][1])==('held',None)
            assert pub(rev,ins={'__x558_wrong_instance__':ident})==('held',None)
            assert pub(rev+99)==('held',None)
            counter['held_controls']+=4
            crash=None
            if ident==rows[0][0]:crash='before'
            elif ident==rows[1][0]:crash='after'
            if crash:
                payload=json.dumps([str(db),task,rev,slot,schema,data,crash])
                p=subprocess.run([sys.executable,'-m','tools.x558_schema_work','--child',payload],capture_output=True)
                assert p.returncode==(77 if crash=='before' else 93),p.stderr
                counter['exits']+=1
            status,r=pub(rev)
            assert status==('reuse' if crash=='after' else 'publish') and r
            assert pub(rev)==('reuse',r)
            assert r['valid']==expected
            dep.grant(db,'target:'+task,False);assert pub(rev)==('held',None)
            epoch=dep.grant(db,'target:'+task,True);assert pub(rev)==('held',None)
            counter['held_controls']+=2
            # Renew authority at same original source to isolate revision check.
            nextrev=rev+1
            approval(db,task,nextrev,gold,1,schema,data,sorted(groups),groups,epoch)
            s,r2=pub(nextrev);assert s=='publish' and r2['valid']==expected
            dep.install(db,slot,2,hash_of(schema))
            assert pub(nextrev)==('held',None)
            counter['held_controls']+=1
            approval(db,task,nextrev+1,gold,2,schema,data,sorted(groups),groups,epoch)
            s,r3=pub(nextrev+1);assert s=='publish' and r3['valid']==expected
            assert pub(nextrev+1)==('reuse',r3)
            counter['correct']+=1
            traces.append(dict(id=ident,gold=gold,order=order,initial=initial,rev=rev,receipts=[r,r2,r3],exit=crash,holds=7))
        child=resource.getrusage(resource.RUSAGE_CHILDREN)
        elapsed=time.perf_counter()-wall;spent=time.process_time()-cpu+child.ru_utime+child.ru_stime-child0.ru_utime-child0.ru_stime+source_cpu
        results[arm]=dict(counters=dict(counter),cpu=spent,wall=elapsed,db_bytes=db.stat().st_size,traces=sorted(traces,key=lambda r:r['id']))
        db.unlink()
    return dict(groups=len(groups),rows=len(rows),source_cpu=source_cpu,combined_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,total_wall=time.perf_counter()-w0,arms=results)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',nargs='?',type=Path);p.add_argument('out',nargs='?',type=Path);p.add_argument('--reverse',action='store_true');p.add_argument('--child');a=p.parse_args()
    if a.child:
        db,t,r,slot,s,d,crash=json.loads(a.child)
        worker.publish(db,t,r,slot,s,d,KEY,crash)
        sys.exit(1)
    a.out.mkdir(parents=True,exist_ok=True)
    result=run(a.root,a.out,a.reverse)
    (a.out/'trace.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
