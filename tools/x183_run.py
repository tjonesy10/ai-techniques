"""Actual concurrent O_DIRECT reads and live consumer wait using fixed CPU hash workloads."""
import argparse,collections,concurrent.futures as cf,hashlib,json,mmap,os,pathlib,resource,time
from . import x179_run as src
POLICIES=('global-shuffle','global-edf','partition-edf')
STEPS=range(192,288);BUFFERS=tuple(bytes([i+1])*n for i,n in enumerate((256*1024,4*1024**2,8*1024**2)))
def read(fd,page,begin):
    t=time.perf_counter_ns()-begin
    with mmap.mmap(-1,4096) as buf:
        n=os.preadv(fd,[buf],page*4096);assert n==4096
        data=buf[:]
    return data,t,time.perf_counter_ns()-begin
def run(hist,root,layout,batch,policy,f,started):
    gs=src.LAYOUTS[layout];fds={g:os.open(root/f'{layout}-{g}.bin',os.O_RDONLY|os.O_DIRECT) for g in gs};cache=src.Cache(gs,policy)
    try:
        with cf.ThreadPoolExecutor(max_workers=4) as pool:
            for step in STEPS:
                assert time.perf_counter()-started<180 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<1024**2
                pages=src.requests(hist,batch,step,gs);data={};futures={};events=[];miss=[];begin=time.perf_counter_ns();peak=cache.count()
                now=lambda:time.perf_counter_ns()-begin
                for k in sorted(pages):
                    v=cache.get(k)
                    if v is None:miss.append(k)
                    else:
                        t=now();data[k]=v;events.append([list(k),'hit',t,t,t])
                issue=sorted(miss,key=lambda k:src.dispatch(k,step,pages,policy));sub={}
                for k in issue:
                    sub[k]=now();futures[k]=pool.submit(read,fds[k[0]],k[1],begin)
                submitted=now();site_times=[];checks=[]
                for site,b in enumerate(BUFFERS):
                    t0=now();checks.append(hashlib.sha256(b).hexdigest());t1=now()
                    for k in pages:
                        if any(x[0]==site for x in pages[k]) and k in futures:
                            data[k]=futures[k].result()[0]
                    t2=now();site_times.append([t0,t1,t2])
                for k in issue:
                    v,t0,t1=futures[k].result();data[k]=v;events.append([list(k),'read',sub[k],t0,t1]);cache.put(k,v);peak=max(peak,cache.count())
                h=hashlib.sha256();logical=0
                for k in sorted(pages):
                    for site,o,a,offset,n in pages[k]:
                        v=data[k][offset:offset+64];assert v==src.val(site,o,a);h.update(v);logical+=n
                elapsed=now();r=dict(layout=layout,batch=batch,policy=policy,step=step,events=events,logical=logical,digest=h.hexdigest(),checks=checks,cache_pages=cache.count(),peak_pages=peak,submitted_ns=submitted,site_times=site_times,wait_ns=sum(c-b for a,b,c in site_times),compute_ns=sum(b-a for a,b,c in site_times),step_elapsed_ns=elapsed)
                f.write(json.dumps(r,separators=(',',':'))+'\n')
    finally:
        for d in fds.values():os.close(d)
def main():
    p=argparse.ArgumentParser();p.add_argument('cases',type=pathlib.Path);p.add_argument('files',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);p.add_argument('--reverse',action='store_true');a=p.parse_args();st=time.perf_counter();hist=src.old.histories(a.cases);a.files.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
    files,setup=src.makefiles(a.files);scenarios=[(l,b,p) for l in src.LAYOUTS for b in (1,6) for p in POLICIES]
    with (a.out/'receipt.jsonl').open('w') as f:
        for l,b,p in reversed(scenarios) if a.reverse else scenarios:run(hist,a.files,l,b,p,f,st)
    stats=dict(files=files,setup_s=setup,total_s=time.perf_counter()-st,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,scenarios=len(scenarios),receipt_sha256=hashlib.sha256((a.out/'receipt.jsonl').read_bytes()).hexdigest())
    (a.out/'timing.json').write_text(json.dumps(stats,indent=2)+'\n');print(stats)
if __name__=='__main__':main()
