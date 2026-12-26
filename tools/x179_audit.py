"""Independent direct-read trace accounting; timing intentionally not exact-repeat metric."""
import argparse,collections,copy,hashlib,json,math,pathlib,statistics
from . import x146_run as trace
LAYOUTS={'separate':('0','1','2'),'packed':('012',),'grouped':('0','12')}
POLICIES=('none-edf','global-shuffle','global-edf','partition-edf')
D=(300000,3000000,9300000)
def make_requests(hist,batch,step,groups):
    at=3+(step if step<256 else step-256);counts=collections.Counter()
    for h in hist[:batch]:
        for o in [2,3]:
            address=int(hashlib.sha256(':'.join(str(x) for x in h[at-o+1:at+1]).encode()).hexdigest()[:16],16)%4096
            counts[o,address]+=1
    pages=collections.defaultdict(list)
    for (o,a),count in sorted(counts.items()):
        index=(o-2)*4096+a
        for group in groups:
            capacity=4096//(len(group)*64);page=index//capacity
            for j,site in enumerate(group):
                pages[group,page].append((int(site),o,a,(index%capacity*len(group)+j)*64,count))
    return pages
def check(row,hist,cache):
    layout=row['layout'];batch=row['batch'];policy=row['policy'];step=row['step'];gs=LAYOUTS[layout];pages=make_requests(hist,batch,step,gs)
    caps=dict(zip(gs,([48,8,8] if len(gs)==3 else [48,16] if len(gs)==2 else [64]))) if policy.startswith('partition') else {'all':0 if policy.startswith('none') else 64}
    def g(k):return k[0] if policy.startswith('partition') else 'all'
    def get(k):
        x=cache[g(k)]
        if k not in x:return False
        x.remove(k);x.append(k);return True
    def put(k):
        x=cache[g(k)]
        if caps[g(k)]:
            if k in x:x.remove(k)
            x.append(k)
            while len(x)>caps[g(k)]:x.pop(0)
    events=[];miss=[];peak=sum(map(len,cache.values()))
    for k in sorted(pages):
        if get(k):events.append((k,'hit'))
        else:miss.append(k)
    def order(k):
        return (min(x[0] for x in pages[k]) if policy.endswith('edf') else 0,hashlib.sha256(f'{step}:{k[0]}:{k[1]}'.encode()).digest(),k)
    for k in sorted(miss,key=order):
        events.append((k,'read'));put(k);peak=max(peak,sum(map(len,cache.values())))
    assert [(tuple(k),mode) for k,mode,_,_ in row['events']]==events
    assert row['cache_pages']==sum(map(len,cache.values())) and row['peak_pages']==peak<=sum(caps.values())
    prev=0;arrival={};dur=[]
    for k,mode,t,read in row['events']:
        assert t>=prev and 0<=read<=t-prev and t<=row['step_elapsed_ns'];prev=t;arrival[tuple(k)]=t
        if mode=='read':assert read>0;dur.append(read)
        else:assert read==0
    ready=[0,0,0];h=hashlib.sha256();n=0
    for k in sorted(pages):
        for site,o,a,offset,count in pages[k]:
            h.update(hashlib.sha256(f'{site}:{o}:{a}'.encode()).digest()*2);n+=count;ready[site]=max(ready[site],arrival[k])
    assert row['logical']==n and row['digest']==h.hexdigest() and row['ready_ns']==ready
    stall=0
    for r,d in zip(ready,D):stall=max(stall,r-d)
    assert row['stall_ns']==stall
    semantic={k:row[k] for k in ('layout','batch','policy','step','logical','digest','cache_pages','peak_pages')}
    semantic['events']=[(list(k),m) for k,m in events]
    return semantic,dur

def percentile(x,p):return sorted(x)[max(0,math.ceil(len(x)*p)-1)] if x else None
def one(path,hist,controls):
    groups=collections.defaultdict(list)
    for line in (path/'receipt.jsonl').read_text().splitlines():
        r=json.loads(line);groups[r['layout'],r['batch'],r['policy']].append(r)
    assert set(groups)=={(l,b,p) for l in LAYOUTS for b in (1,6) for p in POLICIES}
    allstats={};semhash={};rejected=0
    for (l,b,p),rows in sorted(groups.items()):
        assert [r['step'] for r in rows]==list(range(384));gs=LAYOUTS[l];cache={g:[] for g in gs} if p.startswith('partition') else {'all':[]};h=hashlib.sha256();stats=collections.defaultdict(list)
        for r in rows:
            if controls and not rejected:
                for i in range(6):
                    x=copy.deepcopy(r);cc=copy.deepcopy(cache)
                    if i==0:x['events'][0][0][1]+=1
                    elif i==1:x['digest']='0'*64
                    elif i==2:x['cache_pages']+=1
                    elif i==3:x['stall_ns']+=1
                    elif i==4:x['ready_ns'][0]+=1
                    else:x['events'][0][3]=-1
                    try:check(x,hist,cc)
                    except AssertionError:rejected+=1
                    else:raise AssertionError('corruption accepted')
            sem,dur=check(r,hist,cache);h.update(json.dumps(sem,sort_keys=True,separators=(',',':')).encode());stats[r['step']//128].append((r,dur))
        name=f'{l}/{b}/{p}';semhash[name]=h.hexdigest();allstats[name]={}
        for phase,rr in stats.items():
            stall=[r['stall_ns'] for r,_ in rr];elapsed=[r['step_elapsed_ns'] for r,_ in rr];reads=[d for _,ds in rr for d in ds]
            hits=sum(sum(e[1]=='hit' for e in r['events']) for r,_ in rr)
            allstats[name][str(phase)]=dict(steps=len(rr),mean_stall_ns=statistics.mean(stall),p95_stall_ns=percentile(stall,.95),mean_elapsed_ns=statistics.mean(elapsed),p95_elapsed_ns=percentile(elapsed,.95),reads=len(reads),read_bytes=len(reads)*4096,hits=hits,mean_read_ns=statistics.mean(reads) if reads else None,p50_read_ns=percentile(reads,.5),p95_read_ns=percentile(reads,.95),logical_slices=sum(r['logical'] for r,_ in rr),peak_cache_pages=max(r['peak_pages'] for r,_ in rr))
    return allstats,semhash,rejected
def main():
    p=argparse.ArgumentParser();p.add_argument('cases',type=pathlib.Path);p.add_argument('first',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();hist=trace.histories(a.cases)
    x,h,c=one(a.first,hist,True);y,h2,_=one(a.repeat,hist,False);assert h==h2 and c==6
    ft=[json.loads((q/'timing.json').read_text()) for q in (a.first,a.repeat)];assert ft[0]['files']==ft[1]['files']
    gates=[];partition=[]
    for i,s in enumerate((x,y)):
        for b in (1,6):
            for phase in ('1','2'):
                def compare(l,p,l2,p2,threshold):
                    f=s[f'{l}/{b}/{p}'][phase];g=s[f'{l2}/{b}/{p2}'][phase]
                    passed=g['mean_stall_ns']>0 and f['mean_stall_ns']<=threshold*g['mean_stall_ns'] and f['p95_stall_ns']<=g['p95_stall_ns'] and f['read_bytes']<=1.15*g['read_bytes']
                    return dict(repeat=i,batch=b,phase=phase,layout=l,passed=passed)
                gates.append(compare('grouped','global-edf','packed','global-edf',.8))
                for l in LAYOUTS:partition.append(compare(l,'partition-edf',l,'global-edf',.9))
    result=dict(first=x,repeat=y,semantic_hashes=h,repeat_semantic_exact=True,corruptions_rejected=c,step_receipts=2*24*384,grouped_gates=gates,partition_gates=partition,first_timing=ft[0],repeat_timing=ft[1]);a.out.write_text(json.dumps(result,indent=2)+'\n')
    print('grouped gates',sum(x['passed'] for x in gates),'/',len(gates),'partition',sum(x['passed'] for x in partition),'/',len(partition),'receipts',result['step_receipts'])
if __name__=='__main__':main()
