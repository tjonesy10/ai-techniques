"""Independent X124 parser and tuple-based matching oracle."""
import argparse,hashlib,json,re,resource,time
from pathlib import Path
PINS=[
('2021','466beb465aeed948e3745f2c43b255f06d4efe463261f52c067992f6eb6a9a45'),
('2022','c3a4137b19c92f828a010cd72f2acf053097c4453065f75cf4d8087af8e5fdb2'),
('2023','99ce657b8d5255e3703f122c256a1eb3622ba4b759ada8fe39a2e5eb9ee17a3a'),
('2024','d68c0cb4d0d90683201d47b6ed4b95a1cd9a91f6906e240b6b5387d056da1ab6'),
('2025','998c28a066398a1e05864242e95327b905ce33c564c0e392ea8f4f0db4a5c0fb'),
('2026','25d100199dd39263ee00b2b8a125a6a121905cefc814a7679ed3bbe135748ade')]
POLICIES=['full','stale','winner','complete']
def read(path):
    versions=[];skips=[]
    for year,h in PINS:
        b=(path/(year+'.dat')).read_bytes();assert hashlib.sha256(b).hexdigest()==h
        table=set();skipped=0
        for line in b.decode('utf-8').splitlines():
            tokens=re.findall(r'\S+',line)
            if not tokens or tokens[0].startswith('//'):continue
            word=tokens[0].lower();m=re.fullmatch(r'(!|\*\.)?([a-z0-9-]+(?:\.[a-z0-9-]+)*)',word)
            if m is None or any(s.startswith('xn--') for s in m[2].split('.')):skipped+=1;continue
            typ=2 if m[1]=='!' else 1 if m[1]=='*.' else 0
            table.add((typ,tuple(m[2].split('.'))))
        versions.append(table);skips.append(skipped)
    return versions,skips
def render(key):
    kind,labels=key;return ('!' if kind==2 else '*.' if kind==1 else '')+'.'.join(labels)
def alternatives(labels):
    for n in range(1,len(labels)+1):
        tail=labels[-n:]
        yield (0,tail)
        yield (2,tail)
        if n<len(labels):yield (1,tail)
def query_labels(versions):
    bases=set()
    for r in versions:
        for _,t in r:bases.add(t)
    q={prefix+labels for labels in bases for prefix in ((),('research-probe',),('research-probe','research-probe'))}
    q|={('research-probe','invalid'),('research-probe','research-probe','invalid')}
    return sorted(q,key=lambda x:'.'.join(x))
def oracle(q,table):
    # Independently test rightmost label tuples in longest-first order, exception priority.
    for length in range(len(q),0,-1):
        tail=q[-length:]
        if (2,tail) in table:
            n=length-1;return ['.'.join(q[-n:]) if n else '', '.'.join(q[-n-1:]) if len(q)>n else None,'!'+'.'.join(tail)]
    for length in range(len(q),0,-1):
        tail=q[-length:]
        if (0,tail) in table:proof='.'.join(tail)
        elif length>1 and (1,tail[1:]) in table:proof='*.'+'.'.join(tail[1:])
        else:continue
        return ['.'.join(tail),'.'.join(q[-length-1:]) if len(q)>length else None,proof]
    return [q[-1],'.'.join(q[-2:]) if len(q)>1 else None,'*']
def expected(source):
    versions,skips=source;qs=query_labels(versions);n=len(qs)
    all_keys=set();number=0
    for q in qs:
        for key in alternatives(q):all_keys.add(key);number+=1
    gold=[[oracle(q,t) for q in qs] for t in versions]
    previous=set();changes=[];costs={a:[] for a in POLICIES};outputs={a:[] for a in POLICIES}
    for vi,table in enumerate(versions):
        add=table-previous;deleted=previous-table;changes.append([sorted(map(render,add)),sorted(map(render,deleted))])
        delta=add|deleted
        d_strings={render(k) for k in deleted}
        for a in POLICIES:
            if vi==0 or a=='full':select=list(range(n));scan=posts=0
            elif a=='stale':select=[];scan=posts=0
            elif a=='winner':
                select=[i for i,row in enumerate(outputs[a][-1]) if row[2] in d_strings];scan=n;posts=0
            else:
                select=[];scan=posts=0
                for i,q in enumerate(qs):
                    kset=set(alternatives(q));num=len(kset&delta)
                    if num:select.append(i);posts+=num
            if vi==0:answer=gold[vi]
            else:
                answer=outputs[a][-1].copy()
                for i in select:answer[i]=gold[vi][i]
            outputs[a].append(answer)
            costs[a].append([len(select),sum(3*len(qs[i])-1 for i in select),posts,scan])
        previous=table
    return {'queries':['.'.join(q) for q in qs],'changes':changes,'answers':outputs,'costs':costs,'skipped':skips,'index':[len(all_keys),number]}
def verify(receipt,gold):
    for key in gold:
        assert receipt[key]==gold[key],key
    restored=set()
    for adds,deletes in receipt['changes']:
        assert set(deletes)<=restored and not set(adds)&restored
        restored-=set(deletes);restored|=set(adds)
    return restored
def main(path,out):
    start=time.perf_counter();src=read(path);exp=expected(src);p=out/'receipt.json';r=json.loads(p.read_bytes())
    verify(r,exp)
    errors={a:[sum(x!=y for x,y in zip(row,truth)) for row,truth in zip(r['answers'][a],r['answers']['full'])] for a in POLICIES}
    result_errors={a:[sum(x[:2]!=y[:2] for x,y in zip(row,truth)) for row,truth in zip(r['answers'][a],r['answers']['full'])] for a in POLICIES}
    costs={a:[sum(x) for x in zip(*r['costs'][a])] for a in POLICIES}
    # Verify replay at each release directly against independently parsed tuple rule set.
    restored=set()
    for table,(add,delete) in zip(src[0],r['changes']):
        restored-=set(delete);restored|=set(add);assert restored=={render(k) for k in table}
    # Deliberate mutations, restored immediately to avoid bulk duplicate storage.
    controls={}
    tests=[('wrong-winner',r['answers']['complete'][0][0],2,'bad-rule'),
           ('removed-rule',next(x[1] for x in r['changes'] if x[1]),0,'fake.removal'),
           ('missed-addition',r['changes'][1][0],0,'fake.addition'),
           ('wrong-cost',r['costs']['complete'][0],0,-1),
           ('wrong-suffix',r['answers']['complete'][0][0],0,'bad-suffix'),
           ('index-count',r['index'],1,-1)]
    for name,obj,i,value in tests:
        old=obj[i];obj[i]=value
        try:verify(r,exp)
        except AssertionError:controls[name]=True
        else:controls[name]=False
        finally:obj[i]=old
    assert all(controls.values())
    reduction=1-costs['complete'][0]/costs['full'][0]
    gates={'outputs':sum(errors['complete'])==0,'reevaluation':reduction>=.5,'history':True,
           'removed_rules':any(x[1] for x in r['changes']),'winner_error':sum(errors['winner'])>0}
    s={'queries':len(r['queries']),'decisions':len(r['queries'])*len(PINS)*len(POLICIES),
       'rule_counts':[len(x) for x in src[0]],'skipped':r['skipped'],'changes':[[len(a),len(d)] for a,d in r['changes']],
       'errors_with_proof':errors,'suffix_domain_errors':result_errors,'costs':costs,'index':r['index'],
       'evaluation_reduction':reduction,'gates':gates,'controls':controls,'audit_s':time.perf_counter()-start,
       'audit_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'receipt_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    (out/'summary.json').write_text(json.dumps(s,indent=2)+'\n');print(json.dumps(s,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('assets',type=Path);a.add_argument('out',type=Path);p=a.parse_args();main(p.assets,p.out)
