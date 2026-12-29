"""Bounded active skill induction, preserving exact probe receipts."""
from pathlib import Path
import gzip,hashlib,json,random,time,resource,sys
import numpy as np
from runtime.wsp_hidden import Machine,words,distinguishing_word
from runtime.wsp_conformance import expansion
MODES=('cold','cost','retained','reset')
PATTERNS=('0011','0101','1100','1010','00110','01010','11001','10101')
def obj(m):return dict(table=m.table,outputs=m.outputs)
def detector(pattern):
    p=tuple(map(int,pattern));n=len(p)
    def nxt(i,s):
        if i==n:return n
        u=p[:i]+(s,)
        return max(k for k in range(n+1) if k<=len(u) and u[len(u)-k:]==p[:k])
    return Machine(tuple(tuple(nxt(i,s) for s in (0,1)) for i in range(n+1)),tuple(int(i==n) for i in range(n+1)))
def choose(pred,ids,qs,mode):
    count=pred[ids].sum(axis=0).astype(np.int64)
    val=np.minimum(count,len(ids)-count)
    if mode!='cost':return int(np.argmax(val)) if val.max() else None
    best=None
    for j,v in enumerate(val):
        if v and (best is None or v*(1+len(qs[best]))>val[best]*(1+len(qs[j]))):best=j
    return best
def learn(pred,low,qs,teacher,mode):
    both=np.arange(len(pred));small=low.copy();records=[]
    phase='small' if mode in ('retained','reset') else 'full'
    while len(both)>1:
        if phase=='small':
            if len(small)==0:phase='full';continue
            if len(small)==1:phase='challenge';continue
            q=choose(pred,small,qs,'cold')
        elif phase=='challenge':
            desired=pred[small[0]]
            diff=(pred[both]!=desired).sum(axis=0)
            q=int(np.argmax(diff)) if diff.max() else None
        else:q=choose(pred,both,qs,mode)
        if q is None:break
        y=teacher.trace(qs[q])[-1]
        both=both[pred[both,q]==y]
        small=small[pred[small,q]==y]
        records.append([phase,q,y,len(both),len(small)])
        if phase=='challenge' and not len(small):
            phase='full'
            if mode=='reset':both=np.arange(len(pred));small=low.copy()
    return (int(both[0]) if len(both)==1 else None),records,len(both)
def cohort(machines,pred):
    qs=words(6);exclude=set()
    for raw in (json.loads(Path('runs/X459-dev-001/fixtures.json').read_text())['fixtures'],json.loads(gzip.decompress(Path('runs/X460-dev-001/receipts.json.gz').read_bytes()))):
        for row in raw:
            m=row['teacher'];m=Machine(tuple(map(tuple,m['table'])),tuple(m['outputs']))
            exclude.add(tuple(m.trace(w)[-1] for w in qs))
    rng=random.Random(4612026)
    pools={k:[i for i,m in enumerate(machines) if (len(m.table)<=3)==(k=='three') and tuple(pred[i]) not in exclude] for k in ('three','four')}
    return [(k,machines[i]) for k,num in [('three',32),('four',48)] for i in rng.sample(pools[k],num)]+[('outside',detector(p)) for p in PATTERNS]
def run(out):
    out.mkdir(exist_ok=True,parents=True);t0=time.process_time();wall=time.perf_counter()
    machines,pred,packed,_=expansion(); qs=words(6); low=np.array([i for i,m in enumerate(machines) if len(m.table)<=3]);build=time.process_time()-t0
    cases=cohort(machines,pred); records=[];summary={}
    for i,(group,teacher) in enumerate(cases):
        rng=random.Random(4619000+i);panel=[tuple(rng.randrange(2) for _ in range(n)) for n in (8,12,16,24) for _ in range(4)]
        r=dict(index=i,group=group,teacher=obj(teacher),panel=panel,arms={})
        for mode in MODES:
            start=time.process_time();idx,trail,left=learn(pred,low,qs,teacher,mode);cpu=time.process_time()-start
            candidate=machines[idx] if idx is not None else None
            witness=distinguishing_word(candidate,teacher) if candidate else None
            checks=[[teacher.trace(w)[-1],candidate.trace(w)[-1]] for w in panel] if candidate else []
            panel_reject=any(a!=b for a,b in checks)
            r['arms'][mode]=dict(candidate=obj(candidate) if candidate else None,trail=trail,left=left,witness=witness,panel_checks=checks)
            s=summary.setdefault(group,{}).setdefault(mode,dict(correct=0,false=0,hold=0,panel_reject=0,false_after_panel=0,calls=0,symbols=0,repeat=0,cpu_s=0.))
            s['calls']+=len(trail);s['symbols']+=sum(len(qs[x[1]]) for x in trail);s['repeat']+=len(trail)-len({x[1] for x in trail});s['cpu_s']+=cpu
            s['correct']+=candidate is not None and witness is None;s['false']+=witness is not None;s['hold']+=candidate is None;s['panel_reject']+=panel_reject;s['false_after_panel']+=witness is not None and not panel_reject
        records.append(r)
    raw=(json.dumps(records,sort_keys=True,separators=(',',':'))+'\n').encode();(out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    score=dict(groups=summary,cases=len(cases),classes=len(pred),small_classes=len(low),bank_sha256=hashlib.sha256(packed.tobytes()).hexdigest(),receipt_sha256=hashlib.sha256(raw).hexdigest(),build_cpu_s=build,cpu_s=time.process_time()-t0,wall_s=time.perf_counter()-wall,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/'score.json').write_text(json.dumps(score,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]))
