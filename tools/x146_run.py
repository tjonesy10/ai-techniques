"""Exact-content lookup trace with simulated I/O service and cache placement."""
import argparse,hashlib,json,math,resource,time
from collections import Counter,OrderedDict
from functools import lru_cache
from pathlib import Path

LAYOUTS={'separate':('0','1','2'),'packed':('012',),'grouped':('0','12')}
POLICIES=('none-fifo','none-edf','lru-fifo','lru-edf','static-edf','partition-edf')
DEADLINES=(3000,30000,93000) # 0.1 microsecond ticks
BUDGET=4096
HASH='6629258e4ca523a2b4253ea0979db8f5a74624d5da56517ada3d011eac55b7c2'
def h(x):return hashlib.sha256(x.encode()).digest()
def u(x):return int.from_bytes(h(x)[:8],'big')
@lru_cache(None)
def size(key):return 64*len(key.split(':')[0])
@lru_cache(None)
def deadline(key):return DEADLINES[int(key[0])]
@lru_cache(None)
def getrow(site,order,address):return h(f'{site}:{order}:{address}')*2
@lru_cache(None)
def getrecord(key):
    group,order,address=key.split(':')
    return b''.join(getrow(site,order,address) for site in group)
@lru_cache(None)
def dev(key,devices):return u(key)%devices
def service(step,key):return 1200+350*(size(key)//64)+3*(u(f'{step}:{key}')%101)
def histories(cases):
    assert hashlib.sha256(cases.read_bytes()).hexdigest()==HASH
    j=json.loads(cases.read_text());return [c['prompt'] for c in j['cases']['1024'] if c['kind']=='text']
def workload(hist,batch):
    assert len(hist)==6
    out=[]
    for step in range(768):
        phase=0 if step<256 else 1 if step<512 else 2
        raw=Counter()
        for j in range(batch):
            i=(j+(phase==2))%6;pos=(512+step-512 if phase==2 else 3+step)+128*(j//6)
            for order in (2,3):
                address=u(':'.join(str(t) for t in hist[i][pos-order+1:pos+1]))%4096
                raw[(order,address)]+=1
        out.append(raw)
    return out
def records(raw,groups):
    rec={}
    for (order,address),n in raw.items():
        for group in groups:rec[f'{group}:{order}:{address}']=n
    return rec
def percentile(nums,p):return sorted(nums)[math.ceil(p*len(nums))-1]
class Cache:
    def __init__(self,policy,groups):
        self.policy=policy
        if policy.startswith('none') or policy.startswith('static'):self.caps={'all':0 if policy.startswith('none') else BUDGET}
        elif policy.startswith('partition'):
            if len(groups)==1:self.caps={groups[0]:BUDGET}
            else:self.caps={g:(3072 if i==0 else 1024 if i==1 else 0) for i,g in enumerate(groups)}
        else:self.caps={'all':BUDGET}
        self.data={g:OrderedDict() for g in self.caps};self.bytes={g:0 for g in self.caps};self.peak=0
    def group(self,key):return key.split(':')[0] if self.policy.startswith('partition') else 'all'
    def hit(self,key):
        g=self.group(key);d=self.data[g]
        if key not in d:return None
        if not self.policy.startswith('static'):d.move_to_end(key)
        return d[key]
    def fill(self,key,value):
        group=self.group(key);cap=self.caps[group];d=self.data[group]
        if len(value)>cap:return
        if key in d:d.move_to_end(key);return
        while self.bytes[group]+len(value)>cap:
            _,old=d.popitem(last=False);self.bytes[group]-=len(old)
        d[key]=value;self.bytes[group]+=len(value)
        self.peak=max(self.peak,sum(self.bytes.values()));assert self.peak<=BUDGET
def sim(trace,groups,devices,policy):
    cache=Cache(policy,groups);phase_rows=[[],[],[]];digests=[hashlib.sha256() for _ in range(3)];counts=Counter()
    for step,raw in enumerate(trace):
        phase=step//256
        rec=records(raw,groups);keys=sorted(rec)
        setup_bytes=setup_records=0
        if phase==1 and step==256 and policy=='static-edf':
            remaining=BUDGET
            for key,n in sorted(counts.items(),key=lambda kv:(-kv[1],kv[0])):
                if size(key)<=remaining:
                    cache.fill(key,getrecord(key));remaining-=size(key);setup_records+=1;setup_bytes+=size(key)
        if phase==0 and policy=='static-edf':
            counts.update(rec)
        arrivals={};values={};hits=set();misses=[]
        for key in keys:
            val=cache.hit(key)
            if val is None:misses.append(key)
            else:arrivals[key]=150;values[key]=val;hits.add(key)
        if policy.endswith('edf'):misses.sort(key=lambda k:(deadline(k),k))
        device_ready=[0]*devices
        for key in misses:
            i=dev(key,devices);device_ready[i]+=service(step,key);arrivals[key]=device_ready[i];values[key]=getrecord(key)
        for key in sorted(misses,key=lambda k:(arrivals[k],k)):
            if not policy.startswith(('none','static')):cache.fill(key,values[key])
        ready=[0]*3;logical_hits=logical=invalid=0
        for key in keys:
            group,order,address=key.split(':');value=values[key]
            for i,site in enumerate(group):
                now=int(site);ready[now]=max(ready[now],arrivals[key]);logical+=rec[key]
                logical_hits+=rec[key]*(key in hits)
                if value[i*64:(i+1)*64]!=getrow(site,order,address):invalid+=rec[key]
        stall=0
        for i,deadline_tick in enumerate(DEADLINES):stall+=max(0,ready[i]-deadline_tick-stall)
        row=dict(stall=stall,reads=len(misses),bytes=sum(size(k) for k in misses)+setup_bytes,setup_bytes=setup_bytes,setup_records=setup_records,logical=logical,logical_hits=logical_hits,physical=len(keys),physical_hits=len(hits),invalid=invalid,cache_bytes=sum(cache.bytes.values()))
        phase_rows[phase].append(row)
        digests[phase].update(json.dumps([step,row,[(k,arrivals[k],k in hits) for k in keys]],sort_keys=True,separators=(',',':')).encode())
    out=[]
    for phase,rows in enumerate(phase_rows):
        stalls=[r['stall'] for r in rows];out.append(dict(phase=phase,steps=len(rows),mean_stall_ticks=sum(stalls)/len(stalls),p95_stall_ticks=percentile(stalls,.95),max_stall_ticks=max(stalls),disk_bytes=sum(r['bytes'] for r in rows),disk_reads=sum(r['reads']+r['setup_records'] for r in rows),setup_bytes=sum(r['setup_bytes'] for r in rows),logical=sum(r['logical'] for r in rows),logical_hits=sum(r['logical_hits'] for r in rows),physical=sum(r['physical'] for r in rows),physical_hits=sum(r['physical_hits'] for r in rows),invalid=sum(r['invalid'] for r in rows),peak_cached_at_step_end=max(r['cache_bytes'] for r in rows),digest=digests[phase].hexdigest()))
    return out
def main(cases,out):
    start=time.perf_counter();hist=histories(cases);out.mkdir(exist_ok=True,parents=True)
    with (out/'receipt.jsonl').open('w') as f:
        for batch in (1,6,12):
            trace=workload(hist,batch)
            for layout,groups in LAYOUTS.items():
                for devices in (1,2):
                    for policy in POLICIES:
                        for row in sim(trace,groups,devices,policy):
                            f.write(json.dumps(dict(batch=batch,layout=layout,devices=devices,policy=policy,**row),sort_keys=True,separators=(',',':'))+'\n')
    (out/'timing.json').write_text(json.dumps(dict(wall_s=time.perf_counter()-start,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('cases',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.cases,a.out)
