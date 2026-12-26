"""X124 offline ASCII Public Suffix List projection; no network access."""
import argparse,hashlib,json,resource,time
from collections import defaultdict
from pathlib import Path
PINS={'2021':'466beb465aeed948e3745f2c43b255f06d4efe463261f52c067992f6eb6a9a45',
'2022':'c3a4137b19c92f828a010cd72f2acf053097c4453065f75cf4d8087af8e5fdb2',
'2023':'99ce657b8d5255e3703f122c256a1eb3622ba4b759ada8fe39a2e5eb9ee17a3a',
'2024':'d68c0cb4d0d90683201d47b6ed4b95a1cd9a91f6906e240b6b5387d056da1ab6',
'2025':'998c28a066398a1e05864242e95327b905ce33c564c0e392ea8f4f0db4a5c0fb',
'2026':'25d100199dd39263ee00b2b8a125a6a121905cefc814a7679ed3bbe135748ade'}
POLICIES=('full','stale','winner','complete')
def body(rule):
    return rule[2:] if rule.startswith('*.') else rule[1:] if rule.startswith('!') else rule
def read(path):
    versions=[];skipped=[]
    alphabet=set('abcdefghijklmnopqrstuvwxyz0123456789-')
    for year,h in PINS.items():
        raw=(path/(year+'.dat')).read_bytes();assert hashlib.sha256(raw).hexdigest()==h
        rules=set();skip=0
        for line in raw.decode('utf-8').splitlines():
            line=line.strip()
            if not line or line.startswith('//'):continue
            rule=line.split()[0].lower()
            labels=body(rule).split('.')
            if not all(x and not x.startswith('xn--') and set(x)<=alphabet for x in labels):skip+=1;continue
            rules.add(rule)
        versions.append(rules);skipped.append(skip)
    return versions,skipped
def queries(versions):
    stems={body(r) for rules in versions for r in rules}
    return sorted({prefix+s for s in stems for prefix in ('','research-probe.','research-probe.research-probe.')}|{'research-probe.invalid','research-probe.research-probe.invalid'})
def keys(q):
    labels=q.split('.')
    for i in range(len(labels)):
        suffix='.'.join(labels[i:])
        yield suffix,len(labels)-i,False,False
        yield '!'+suffix,len(labels)-i,True,False
        if i+1<len(labels):
            yield '*.'+'.'.join(labels[i+1:]),len(labels)-i,False,True
def solve(q,rule_set):
    found=[];n=0
    for key,length,exc,wild in keys(q):
        n+=1
        if key in rule_set:found.append((not exc,-length,wild,key))
    winner=min(found) if found else (True,-1,True,'*')
    count=-winner[1]-(not winner[0]);labels=q.split('.');proof=winner[3]
    suffix='.'.join(labels[-count:]) if count else ''
    reg='.'.join(labels[-count-1:]) if len(labels)>count else None
    return [suffix,reg,proof],n
def run(path,out):
    start=time.perf_counter();versions,skipped=read(path);qs=queries(versions);parse_s=time.perf_counter()-start
    t=time.perf_counter();idx=defaultdict(list)
    for i,q in enumerate(qs):
        for key,*_ in keys(q):idx[key].append(i)
    index_s=time.perf_counter()-t
    changes=[];prior=set()
    for rules in versions:
        changes.append([sorted(rules-prior),sorted(prior-rules)]);prior=rules
    restored=set()
    for rules,(adds,deletes) in zip(versions,changes):
        restored.difference_update(deletes);restored.update(adds);assert restored==rules
    answers={};costs={};timing={}
    for arm in POLICIES:
        t=time.perf_counter();cache=[None]*len(qs);history=[];cs=[]
        for vi,rules in enumerate(versions):
            adds,deletes=changes[vi];deleted=set(deletes);postings=0;scanned=0
            if vi==0 or arm=='full':selected=range(len(qs))
            elif arm=='stale':selected=[]
            elif arm=='winner':
                selected=[i for i,a in enumerate(cache) if a[2] in deleted];scanned=len(qs)
            else:
                candidates=set()
                for key in adds+deletes:
                    affected=idx.get(key,[]);postings+=len(affected);candidates.update(affected)
                selected=sorted(candidates)
            probes=0
            for i in selected:
                cache[i],n=solve(qs[i],rules);probes+=n
            history.append(cache.copy());cs.append([len(selected),probes,postings,scanned])
        answers[arm]=history;costs[arm]=cs;timing[arm]=time.perf_counter()-t
    out.mkdir(parents=True,exist_ok=True)
    with (out/'receipt.json').open('w') as f:
        json.dump({'queries':qs,'changes':changes,'answers':answers,'costs':costs,'skipped':skipped,
                   'index':[len(idx),sum(map(len,idx.values()))]},f,ensure_ascii=True,separators=(',',':'))
    (out/'timing.json').write_text(json.dumps({'parse_s':parse_s,'index_s':index_s,'arm_s':timing,'elapsed_s':time.perf_counter()-start,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2)+'\n')
    print('queries',len(qs),'versions',len(versions),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('assets',type=Path);a.add_argument('out',type=Path);p=a.parse_args();run(p.assets,p.out)
