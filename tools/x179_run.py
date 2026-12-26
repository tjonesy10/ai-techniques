"""Measured O_DIRECT lookup layout, computed exposure using nominal deadlines."""
import argparse, collections, hashlib, json, math, mmap, os, pathlib, resource, time
from . import x146_run as old
LAYOUTS={'separate':('0','1','2'),'packed':('012',),'grouped':('0','12')}
POLICIES=('none-edf','global-shuffle','global-edf','partition-edf')
PAGE=4096;RECORDS=8192;DEADLINES=(300_000,3_000_000,9_300_000)
def keyhash(x):return hashlib.sha256(x.encode()).digest()
def val(site,order,addr):return keyhash(f'{site}:{order}:{addr}')*2
def perpage(g):return PAGE//(64*len(g))
def loc(g,ord,addr,site):
    rec=(ord-2)*4096+addr; return (g,rec//perpage(g)),(rec%perpage(g))*64*len(g)+g.index(str(site))*64
def requests(hist,batch,step,groups):
    pos=3+step if step<256 else 3+step-256
    raw=collections.Counter()
    for j in range(batch):
        for order in (2,3):
            addr=int.from_bytes(keyhash(':'.join(map(str,hist[j][pos-order+1:pos+1])))[:8],'big')%4096
            raw[order,addr]+=1
    pages=collections.defaultdict(list)
    for (o,a),n in sorted(raw.items()):
        for g in groups:
            for site in map(int,g):
                k,offset=loc(g,o,a,site);pages[k].append((site,o,a,offset,n))
    return dict(pages)
def makefiles(root):
    out={};start=time.perf_counter()
    for layout,groups in LAYOUTS.items():
        for g in groups:
            p=root/f'{layout}-{g}.bin'
            with p.open('wb') as f:
                for startrec in range(0,RECORDS,perpage(g)):
                    data=bytearray()
                    for r in range(startrec,min(RECORDS,startrec+perpage(g))):
                        o=2+r//4096;a=r%4096;data.extend(b''.join(val(site,o,a) for site in map(int,g)))
                    f.write(data);f.write(bytes(PAGE-len(data)))
                f.flush();os.fsync(f.fileno())
            st=p.stat();out[f'{layout}-{g}']={'size':st.st_size,'allocated_bytes':st.st_blocks*512,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    return out,time.perf_counter()-start
class Cache:
    def __init__(self,groups,policy):
        self.partition=policy.startswith('partition')
        sizes=([48,8,8] if len(groups)==3 else [48,16] if len(groups)==2 else [64])
        self.caps=dict(zip(groups,sizes)) if self.partition else {'all':0 if policy.startswith('none') else 64}
        self.data={g:collections.OrderedDict() for g in self.caps}
    def group(self,k):return k[0] if self.partition else 'all'
    def get(self,k):
        q=self.data[self.group(k)]
        if k not in q:return None
        q.move_to_end(k);return q[k]
    def put(self,k,v):
        g=self.group(k);q=self.data[g];cap=self.caps[g]
        if not cap:return
        q[k]=v;q.move_to_end(k)
        while len(q)>cap:q.popitem(last=False)
    def count(self):return sum(map(len,self.data.values()))
def stall(ready):
    total=0
    for r,d in zip(ready,DEADLINES):total+=max(0,r-d-total)
    return total
def dispatch(k,step,pages,policy):
    h=keyhash(f'{step}:{k[0]}:{k[1]}')
    return (min(x[0] for x in pages[k]) if policy.endswith('edf') else 0,h,k)
def run(hist,root,layout,batch,policy,f):
    gs=LAYOUTS[layout];fds={g:os.open(root/f'{layout}-{g}.bin',os.O_RDONLY|os.O_DIRECT) for g in gs};cache=Cache(gs,policy);buf=mmap.mmap(-1,PAGE)
    try:
        for step in range(384):
            pages=requests(hist,batch,step,gs);data={};arr={};events=[];miss=[];begin=time.perf_counter_ns();ready=[0,0,0];peak=cache.count()
            for k in sorted(pages):
                v=cache.get(k)
                if v is None:miss.append(k)
                else:
                    arr[k]=time.perf_counter_ns()-begin;data[k]=v;events.append([list(k),'hit',arr[k],0])
            for k in sorted(miss,key=lambda k:dispatch(k,step,pages,policy)):
                t=time.perf_counter_ns();n=os.preadv(fds[k[0]],[buf],k[1]*PAGE);read_ns=time.perf_counter_ns()-t;assert n==PAGE
                v=buf[:];arr[k]=time.perf_counter_ns()-begin;data[k]=v;events.append([list(k),'read',arr[k],read_ns]);cache.put(k,v);peak=max(peak,cache.count())
            elapsed=time.perf_counter_ns()-begin;digest=hashlib.sha256();logical=0
            for k in sorted(pages):
                for site,o,a,offset,n in pages[k]:
                    actual=data[k][offset:offset+64];assert actual==val(site,o,a)
                    digest.update(actual);logical+=n;ready[site]=max(ready[site],arr[k])
            receipt=dict(layout=layout,batch=batch,policy=policy,step=step,events=events,logical=logical,digest=digest.hexdigest(),cache_pages=cache.count(),peak_pages=peak,ready_ns=ready,stall_ns=stall(ready),step_elapsed_ns=elapsed)
            f.write(json.dumps(receipt,separators=(',',':'))+'\n')
    finally:
        buf.close()
        for d in fds.values():os.close(d)
def main():
    p=argparse.ArgumentParser();p.add_argument('cases',type=pathlib.Path);p.add_argument('files',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);p.add_argument('--reverse',action='store_true');a=p.parse_args();st=time.perf_counter();hist=old.histories(a.cases);a.files.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
    files,setup=makefiles(a.files);scenarios=[(l,b,p) for l in LAYOUTS for b in (1,6) for p in POLICIES]
    with (a.out/'receipt.jsonl').open('w') as f:
        for l,b,p in reversed(scenarios) if a.reverse else scenarios:run(hist,a.files,l,b,p,f)
    stats=dict(files=files,setup_s=setup,total_s=time.perf_counter()-st,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,scenarios=len(scenarios),receipt_sha256=hashlib.sha256((a.out/'receipt.jsonl').read_bytes()).hexdigest())
    (a.out/'timing.json').write_text(json.dumps(stats,indent=2)+'\n');print(stats)
if __name__=='__main__':main()
