"""Independent address, cache, direct I/O and live consumer dependency receipts."""
import argparse,collections,copy,hashlib,json,pathlib,statistics
from . import x179_audit as old
POLICIES=('global-shuffle','global-edf','partition-edf')
CHECKS=[hashlib.sha256(bytes([i+1])*n).hexdigest() for i,n in enumerate((262144,4194304,8388608))]
def check(r,hist,cache):
    l,b,p,s=(r[k] for k in ('layout','batch','policy','step'));gs=old.LAYOUTS[l];pages=old.make_requests(hist,b,s,gs)
    caps=dict(zip(gs,([48,8,8] if len(gs)==3 else [48,16] if len(gs)==2 else [64]))) if p.startswith('partition') else {'all':64}
    group=lambda k:k[0] if p.startswith('partition') else 'all'
    expected=[];miss=[];peak=sum(map(len,cache.values()))
    for k in sorted(pages):
        q=cache[group(k)]
        if k in q:q.remove(k);q.append(k);expected.append((k,'hit'))
        else:miss.append(k)
    def order(k):return (min(x[0] for x in pages[k]) if p.endswith('edf') else 0,hashlib.sha256(f'{s}:{k[0]}:{k[1]}'.encode()).digest(),k)
    for k in sorted(miss,key=order):
        q=cache[group(k)];q.append(k)
        if len(q)>caps[group(k)]:q.pop(0)
        peak=max(peak,sum(map(len,cache.values())));expected.append((k,'read'))
    assert [(tuple(k),mode) for k,mode,*_ in r['events']]==expected and r['cache_pages']==sum(map(len,cache.values())) and r['peak_pages']==peak<=64
    ready={};last=0
    for key,mode,sub,start,end in r['events']:
        assert 0<=last<=sub<=start<=end<=r['step_elapsed_ns'] and sub<=r['submitted_ns']
        if mode=='hit':assert sub==start==end
        else:assert start<end
        last=sub;ready[tuple(key)]=end
    h=hashlib.sha256();count=0
    for k in sorted(pages):
        for site,o,a,off,n in pages[k]:h.update(hashlib.sha256(f'{site}:{o}:{a}'.encode()).digest()*2);count+=n
    assert r['logical']==count and r['digest']==h.hexdigest() and r['checks']==CHECKS
    assert len(r['site_times'])==3;prev=r['submitted_ns']
    for site,(a,b,c) in enumerate(r['site_times']):
        assert prev<=a<=b<=c<=r['step_elapsed_ns'] and all(ready[k]<=c for k,v in pages.items() if any(x[0]==site for x in v));prev=c
    assert r['wait_ns']==sum(c-b for a,b,c in r['site_times']) and r['compute_ns']==sum(b-a for a,b,c in r['site_times'])
    semantic=(r['step'],r['digest'],r['logical'],expected,r['cache_pages'],r['peak_pages'])
    return semantic,len(miss)
def one(path,hist,controls):
    groups=collections.defaultdict(list)
    for line in (path/'receipt.jsonl').read_text().splitlines():
        r=json.loads(line);groups[r['layout'],r['batch'],r['policy']].append(r)
    assert set(groups)=={(l,b,p) for l in old.LAYOUTS for b in (1,6) for p in POLICIES}
    stats={};digests={};rejected=0
    for (l,b,p),rr in sorted(groups.items()):
        assert [r['step'] for r in rr]==list(range(192,288));cache={g:[] for g in old.LAYOUTS[l]} if p.startswith('partition') else {'all':[]};h=hashlib.sha256();reads=0
        for r in rr:
            if controls and not rejected:
                for i in range(6):
                    x=copy.deepcopy(r);cc=copy.deepcopy(cache)
                    if i==0:x['events'][0][0][1]+=1
                    elif i==1:x['digest']='x'
                    elif i==2:x['cache_pages']+=1
                    elif i==3:x['wait_ns']+=1
                    elif i==4:x['site_times'][0][2]=-1
                    else:x['events'][0][4]=-1
                    try:check(x,hist,cc)
                    except AssertionError:rejected+=1
                    else:raise AssertionError('corruption accepted')
            sem,n=check(r,hist,cache);reads+=n;h.update(repr(sem).encode())
        name=f'{l}/{b}/{p}';digests[name]=h.hexdigest();stats[name]=dict(steps=len(rr),median_wait_ns=statistics.median(r['wait_ns'] for r in rr),mean_wait_ns=statistics.mean(r['wait_ns'] for r in rr),p90_step_ns=old.percentile([r['step_elapsed_ns'] for r in rr],.9),median_step_ns=statistics.median(r['step_elapsed_ns'] for r in rr),median_compute_ns=statistics.median(r['compute_ns'] for r in rr),median_submit_ns=statistics.median(r['submitted_ns'] for r in rr),reads=reads,read_bytes=reads*4096,logical=sum(r['logical'] for r in rr))
    t=json.loads((path/'timing.json').read_text());assert t['receipt_sha256']==hashlib.sha256((path/'receipt.jsonl').read_bytes()).hexdigest()
    return stats,digests,rejected,t
def main():
    p=argparse.ArgumentParser();p.add_argument('cases',type=pathlib.Path);p.add_argument('first',type=pathlib.Path);p.add_argument('second',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();hist=old.trace.histories(a.cases)
    x,h,c,t=one(a.first,hist,True);y,h2,_,t2=one(a.second,hist,False);assert h==h2 and c==6 and t['files']==t2['files']
    gates=[]
    for i,s in enumerate((x,y)):
        b=s['separate/6/global-shuffle'];p=s['separate/6/partition-edf'];w=p['median_wait_ns']/b['median_wait_ns'];wall=p['p90_step_ns']/b['p90_step_ns'];reads=p['read_bytes']/b['read_bytes'];gates.append(dict(repeat=i,wait_ratio=w,wall_ratio=wall,read_ratio=reads,passed=w<=.85 and wall<=1.05 and reads<=1.10))
    result=dict(first=x,repeat=y,semantic_hashes=h,first_timing=t,repeat_timing=t2,repeat_semantic_exact=True,corruptions_rejected=c,step_receipts=2*18*96,gates=gates,gate_pass=all(g['passed'] for g in gates));a.out.write_text(json.dumps(result,indent=2)+'\n');print(gates)
if __name__=='__main__':main()
