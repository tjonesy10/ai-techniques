"""Independent event replay for X146; integer clock, list-based cache."""
import argparse,hashlib,json,math,time,resource
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

L={'separate':[[0],[1],[2]],'packed':[[0,1,2]],'grouped':[[0],[1,2]]}
P=['none-fifo','none-edf','lru-fifo','lru-edf','static-edf','partition-edf']
D=[3000,30000,93000]
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def number(s):return int(sha(s)[:16],16)
@lru_cache(None)
def name(record):return ''.join(str(j) for j in record[0])+':'+str(record[1])+':'+str(record[2])
@lru_cache(None)
def content(site,order,address):return bytes.fromhex(sha(f'{site}:{order}:{address}')*2)
@lru_cache(None)
def payload(r):return b''.join(content(j,r[1],r[2]) for j in r[0])
@lru_cache(None)
def disk_id(r,n):return number(name(r))%n
def trace(cases,batch):
    raw=json.loads(cases.read_text());h=[c['prompt'] for c in raw['cases']['1024'] if c['kind']=='text']
    steps=[]
    for i in range(768):
        req=[]
        for j in range(batch):
            seq=h[(j+(i>=512))%6]
            at=(i if i>=512 else i+3)+128*(j//6)
            for w in (2,3):
                grams=seq[at+1-w:at+1]
                req.append((w,number(':'.join(map(str,grams)))%4096))
        steps.append(req)
    return steps
def run(steps,groups,n,policy):
    groups=[tuple(x) for x in groups]
    caps={():0 if policy.startswith('none') else 4096}
    if policy.startswith('partition'):
        caps={g:(4096 if len(groups)==1 else 3072 if i==0 else 1024 if i==1 else 0) for i,g in enumerate(groups)}
    recent={g:[] for g in caps};resident={};current={g:0 for g in caps};freq=defaultdict(int)
    def partition(r):return r[0] if policy.startswith('partition') else ()
    def insert(r):
        group=partition(r);value=payload(r)
        if len(value)>caps[group]:return
        if r in resident:recent[group].remove(r);recent[group].append(r);return
        while current[group]+len(value)>caps[group]:
            old=recent[group].pop(0);current[group]-=len(resident.pop(old))
        recent[group].append(r);resident[r]=value;current[group]+=len(value)
        assert sum(current.values())<=4096
    store=[[],[],[]];dig=[hashlib.sha256() for _ in range(3)]
    for i,req in enumerate(steps):
        phase=i//256;need=defaultdict(int)
        for o,k in req:
            for g in groups:need[g,o,k]+=1
        keys=sorted(need,key=name);startup=[]
        if i==256 and policy=='static-edf':
            used=0
            for r in sorted(freq,key=lambda r:(-freq[r],name(r))):
                if used+len(payload(r))<=4096:
                    insert(r);used+=len(payload(r));startup.append(r)
        if i<256 and policy=='static-edf':
            for r in keys:freq[r]+=need[r]
        hit=[];missing=[];delivered={};ready={}
        for r in keys:
            if r in resident:
                hit.append(r);delivered[r]=resident[r];ready[r]=150
                if policy!='static-edf':
                    g=partition(r);recent[g].remove(r);recent[g].append(r)
            else:missing.append(r)
        hit_set=set(hit)
        jobs=sorted(missing,key=lambda r:(D[r[0][0]],name(r))) if policy.endswith('edf') else missing
        # independently assign records to per-device queues, then advance each clock
        queues=[[r for r in jobs if disk_id(r,n)==device] for device in range(n)]
        for queue in queues:
            clock=0
            for r in queue:
                clock+=1200+350*len(r[0])+3*(number(f'{i}:{name(r)}')%101);ready[r]=clock;delivered[r]=payload(r)
        if policy.startswith(('lru','partition')):
            for r in sorted(missing,key=lambda r:(ready[r],name(r))):insert(r)
        deadlines=[max(ready[r] for r in keys if j in r[0]) for j in range(3)]
        # The maximum lateness across ordered deadlines equals cumulative exposed stalls.
        stalls=max(0,max(r-d for r,d in zip(deadlines,D)))
        invalid=logical=lh=0
        for o,address in req:
            for j in range(3):
                g=next(g for g in groups if j in g);r=(g,o,address)
                v=delivered[r];offset=64*g.index(j)
                invalid+=v[offset:offset+64]!=content(j,o,address);logical+=1;lh+=r in hit_set
        setup=sum(len(payload(r)) for r in startup)
        row={'stall':stalls,'reads':len(missing),'bytes':sum(len(payload(r)) for r in missing)+setup,'setup_bytes':setup,'setup_records':len(startup),'logical':logical,'logical_hits':lh,'physical':len(keys),'physical_hits':len(hit),'invalid':int(invalid),'cache_bytes':sum(current.values())}
        store[phase].append(row);dig[phase].update(json.dumps([i,row,[(name(r),ready[r],r in hit_set) for r in keys]],sort_keys=True,separators=(',',':')).encode())
    out=[]
    for phase,rows in enumerate(store):
        stall=sorted(r['stall'] for r in rows)
        out.append(dict(phase=phase,steps=256,mean_stall_ticks=sum(stall)/256,p95_stall_ticks=stall[math.ceil(.95*256)-1],max_stall_ticks=stall[-1],disk_bytes=sum(r['bytes'] for r in rows),disk_reads=sum(r['reads']+r['setup_records'] for r in rows),setup_bytes=sum(r['setup_bytes'] for r in rows),logical=sum(r['logical'] for r in rows),logical_hits=sum(r['logical_hits'] for r in rows),physical=sum(r['physical'] for r in rows),physical_hits=sum(r['physical_hits'] for r in rows),invalid=sum(r['invalid'] for r in rows),peak_cached_at_step_end=max(r['cache_bytes'] for r in rows),digest=dig[phase].hexdigest()))
    return out
def validate(row,expected):
    assert row==expected
    assert row['invalid']==0 and row['peak_cached_at_step_end']<=4096 and row['logical_hits']<=row['logical'] and row['physical_hits']<=row['physical']
def main(cases,receipt):
    start=time.perf_counter();assert hashlib.sha256(cases.read_bytes()).hexdigest()=='6629258e4ca523a2b4253ea0979db8f5a74624d5da56517ada3d011eac55b7c2'
    lines=iter(receipt.open());rows=[];controls=0
    for b in (1,6,12):
        t=trace(cases,b)
        for layout,groups in L.items():
            for n in (1,2):
                for policy in P:
                    for out in run(t,groups,n,policy):
                        row=json.loads(next(lines));exp=dict(batch=b,layout=layout,devices=n,policy=policy,**out)
                        validate(row,exp);rows.append(row)
                        if not controls:
                            for field,val in [('batch',0),('phase',9),('disk_bytes',-1),('invalid',1),('peak_cached_at_step_end',4097),('digest','bad')]:
                                try:validate({**row,field:val},exp)
                                except AssertionError:controls+=1
                                else:raise AssertionError(field)
    assert next(lines,None) is None and len(rows)==324 and controls==6
    gates=[]
    for r in rows:
        if r['policy']!='partition-edf' or r['phase']==0:continue
        b=next(x for x in rows if (x['batch'],x['layout'],x['devices'],x['phase'],x['policy'])==(r['batch'],r['layout'],r['devices'],r['phase'],'lru-edf'))
        zero=b['mean_stall_ticks']==0
        pass_=(None if zero else r['mean_stall_ticks']<=.8*b['mean_stall_ticks'] and r['p95_stall_ticks']<=b['p95_stall_ticks'] and r['disk_bytes']<=b['disk_bytes'] and r['invalid']==0)
        gates.append(dict(batch=r['batch'],layout=r['layout'],devices=r['devices'],phase=r['phase'],baseline_stall=b['mean_stall_ticks'],candidate_stall=r['mean_stall_ticks'],baseline_disk_bytes=b['disk_bytes'],candidate_disk_bytes=r['disk_bytes'],gate=pass_))
    print(json.dumps(dict(rows=rows,gates=gates,passes=sum(x['gate'] is True for x in gates),failures=sum(x['gate'] is False for x in gates),unresolved=sum(x['gate'] is None for x in gates),corruptions_rejected=controls,receipt_sha256=hashlib.sha256(receipt.read_bytes()).hexdigest(),audit_wall_s=time.perf_counter()-start,audit_peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('cases',type=Path);p.add_argument('receipt',type=Path);a=p.parse_args();main(a.cases,a.receipt)
