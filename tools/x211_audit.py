"""Separate raw-prefix scanner and projection verifier for X211."""
import argparse,collections,copy,gzip,hashlib,json,pathlib,resource,time

ROOT=pathlib.Path(__file__).resolve().parents[1]
def raw(o):return json.dumps(o,sort_keys=True,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(x).hexdigest()
def projection(case,events):
    if not events:return dict(case=case,count=0,last=None,pause_resume=None,latest=[])
    def fields(e):
        p=e['payload']['event']
        return {'id':e['event_id'],'source':p['source'],'revision':p['revision'],'epoch':p['epoch'],'day':e['day'],'sequence':e['sequence_no']}
    keys=sorted({(e['payload']['event']['kind'],e['payload']['event']['subject'] or '') for e in events})
    result=[]
    for kind,subject in keys:
        selected=max((e for e in events if (e['payload']['event']['kind'],e['payload']['event']['subject'] or '')==(kind,subject)),key=lambda e:e['sequence_no'])
        result.append({'kind':kind,'subject':subject or None,**fields(selected)})
    paused=[e for e in events if e['payload']['event']['kind'] in ('pause_requested','resume_requested')]
    last_pause=max(paused,key=lambda e:e['sequence_no']) if paused else None
    return {'case':case,'count':len(events),'last':fields(max(events,key=lambda e:e['sequence_no'])),'pause_resume':{'kind':last_pause['payload']['event']['kind'],**fields(last_pause)} if last_pause else None,'latest':result}
def commitment(events):
    frames=[]
    for e in events:
        b=raw(e);frames.append(len(b).to_bytes(8,'big')+b)
    return digest(b''.join(frames))
def expected_row(seed,day,pos,case,variant,prefix):
    base=[e for e in prefix if e['obligation_id']==case]
    if variant=='clean':cand=base
    elif variant=='stale':cand=base[:len(base)-1]
    elif variant=='duplicate':cand=base+base[-1:]
    elif variant=='alien':
        other=next((e for e in prefix if e['obligation_id']!=case),None)
        cand=base[:-1]+[other] if other else base+base[-1:]
    elif variant=='mutated':
        ev=copy.deepcopy(base[-1]);ev['event_id']='INVALID-'+ev['event_id'];cand=base[:-1]+[ev]
    else:raise AssertionError(variant)
    expected=commitment(base);actual=commitment(cand);fallback=expected!=actual
    assert fallback==(variant!='clean')
    gold=projection(case,base);proposal=projection(case,cand)
    fc=(len(prefix),sum(len(raw(e)) for e in prefix));cc=(len(cand),sum(len(raw(e)) for e in cand))
    values={'full':(gold,*fc),'unverified':(proposal,*cc),'verified':(gold if fallback else proposal,cc[0]+fc[0]*fallback,cc[1]+fc[1]*fallback)}
    return dict(seed=seed,day=day,cutoff=pos,case=case,variant=variant,expected_hash=expected,observed_hash=actual,fallback=fallback,
                policies={p:dict(projection=digest(raw(s)),rows=n,bytes=b,correct=s==gold) for p,(s,n,b) in values.items()})
def assert_row(actual,expected):assert actual==expected
def main():
    p=argparse.ArgumentParser()
    for k in ('source','first','repeat','output'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();start=time.perf_counter()
    m=json.loads((ROOT/'runs/X211-dev-001/source-manifest.json').read_text())
    for p,h in m['hashes'].items():assert digest((a.source/p).read_bytes())==h
    first=gzip.decompress((a.first/'receipts.json.gz').read_bytes());repeat=gzip.decompress((a.repeat/'receipts.json.gz').read_bytes())
    assert first==repeat;rows=json.loads(first);index=0;controls=0;tally=collections.defaultdict(collections.Counter);overhead={};fallbacks=collections.Counter()
    ncases=collections.Counter();cutoffs=0
    for seed,n in sorted(m['counts'].items()):
        tape=[json.loads(l) for l in (a.source/f'tapes/seed-{seed}.jsonl').read_text().splitlines()];assert len(tape)==n
        assert [e['sequence_no'] for e in tape]==list(range(n)) and len({e['event_id'] for e in tape})==n
        assert [e['day'] for e in tape if e['event_class']=='report_cutoff']==list(range(1,15))
        for pos,e in enumerate(tape):
            if e['event_class']!='report_cutoff':continue
            cutoffs+=1;prefix=[r for r in tape[:pos] if r['event_class'] in ('email','user')]
            cases=sorted({r['obligation_id'] for r in prefix});ncases[seed]+=len(cases)
            for case in cases:
                for variant in ('clean','stale','mutated','alien','duplicate'):
                    ex=expected_row(seed,e['day'],pos,case,variant,prefix);observed=rows[index];index+=1;assert_row(observed,ex)
                    fallbacks[variant]+=int(observed['fallback'])
                    for policy,r in observed['policies'].items():tally[variant,policy].update(rows=r['rows'],bytes=r['bytes'],correct=int(r['correct']),queries=1)
                    if controls==0:
                        for key,val in [('cutoff',-1),('case','WRONG'),('expected_hash','0'*64),('fallback',True)]:
                            bad=copy.deepcopy(observed);bad[key]=val
                            try:assert_row(bad,ex)
                            except AssertionError:controls+=1
                            else:raise AssertionError('accepted corrupt row')
                        for k in ('rows','projection'):
                            bad=copy.deepcopy(observed);bad['policies']['verified'][k]=0 if k=='rows' else '0'*64
                            try:assert_row(bad,ex)
                            except AssertionError:controls+=1
                            else:raise AssertionError('accepted corrupt policy output')
            final=prefix
        size=sum(len(raw(x)) for x in final);num=len(final)
        overhead[seed]=dict(ingest_rows=num,ingest_bytes=size,peak_index_payload_bytes=size,peak_head_digest_payload_bytes=sum(len(k.encode())+32 for k in {x['obligation_id'] for x in final}))
    assert index==len(rows) and controls==6
    tot={f'{v}/{p}':dict(c) for (v,p),c in sorted(tally.items())}
    for path in (a.first,a.repeat):
        timing=json.loads((path/'timing.json').read_text());assert timing['receipt_sha256']==digest(first) and timing['totals']==tot and timing['overhead']==overhead
    clean=tot['clean/verified'];full=tot['clean/full']
    gates=dict(exact=all(tot[f'{v}/verified']['correct']==tot[f'{v}/verified']['queries'] for v in fallbacks),
        faults=fallbacks['clean']==0 and all(n==sum(ncases.values()) for v,n in fallbacks.items() if v!='clean'),
        clean_cost=clean['rows']<=.20*full['rows'] and clean['bytes']<=.20*full['bytes'],
        audit=controls==6)
    result=dict(gates=gates,gate_pass=all(gates.values()),receipt_sha256=digest(first),queries=sum(ncases.values()),by_seed=dict(ncases),cutoffs=cutoffs,verified_rows=index,policy_outcomes=index*3,controls=controls,fallbacks=dict(fallbacks),totals=tot,overhead=overhead,repeat_exact=True,audit_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(result)
if __name__=='__main__':main()
