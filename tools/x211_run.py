"""Source-bound context projection; no hidden policy/action interpretation."""
import argparse,collections,copy,gzip,hashlib,json,pathlib,resource,time

ROOT=pathlib.Path(__file__).resolve().parents[1]
VARIANTS=('clean','stale','mutated','alien','duplicate')
POLICIES=('full','unverified','verified')
def blob(obj):return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def framed(b):return len(b).to_bytes(8,'big')+b
def encode(e):return (e,blob(e))
def project(case,rows):
    if not rows:return {'case':case,'count':0,'last':None,'pause_resume':None,'latest':[]}
    def event(row):
        e=row[0];v=e['payload']['event']
        return dict(id=e['event_id'],source=v['source'],revision=v['revision'],epoch=v['epoch'],day=e['day'],sequence=e['sequence_no'])
    ordered=sorted(rows,key=lambda row:row[0]['sequence_no'])
    latest={};pause=None
    for row in ordered:
        v=row[0]['payload']['event'];key=(v['kind'],v['subject'] or '')
        latest[key]=event(row)
        if v['kind'] in ('pause_requested','resume_requested'):pause={'kind':v['kind'],**event(row)}
    return dict(case=case,count=len(rows),last=event(ordered[-1]),pause_resume=pause,
                latest=[dict(kind=k[0],subject=k[1] or None,**latest[k]) for k in sorted(latest)])
def fingerprint(rows):
    h=hashlib.sha256()
    for _,b in rows:h.update(framed(b))
    return h.hexdigest()
def counts(rows):return len(rows),sum(len(b) for _,b in rows)
def mutate(rows,variant,alien):
    if variant=='clean':return rows
    if variant=='stale':return rows[:-1]
    if variant=='duplicate':return rows+[rows[-1]]
    if variant=='alien':return rows[:-1]+[alien] if alien is not None else rows+[rows[-1]]
    if variant=='mutated':
        e=copy.deepcopy(rows[-1][0]);e['event_id']='INVALID-'+e['event_id']
        return rows[:-1]+[encode(e)]
    raise ValueError(variant)
def load(source):
    pin=json.loads((ROOT/'runs/X211-dev-001/source-manifest.json').read_text())
    for p,h in pin['hashes'].items():assert sha((source/p).read_bytes())==h
    return {s:[json.loads(l) for l in (source/f'tapes/seed-{s}.jsonl').read_text().splitlines()] for s in sorted(pin['counts'])}
def run(source,output):
    start=time.perf_counter();tapes=load(source);receipts=[];overhead={};elapsed=collections.Counter();totals=collections.defaultdict(collections.Counter)
    for seed,tape in tapes.items():
        visible=[];index=collections.defaultdict(list);heads={};ingested_rows=ingested_bytes=0;peak_index=peak_head=0
        for pos,e in enumerate(tape):
            assert pos==e['sequence_no']
            if e['event_class'] in ('email','user'):
                case=e['obligation_id'];row=encode(e);visible.append(row)
                # Authoritative event source maintains independent commitment before cache write.
                if case not in heads:heads[case]=hashlib.sha256()
                heads[case].update(framed(row[1]));ingested_rows+=1;ingested_bytes+=len(row[1])
                index[case].append(row)
            if e['event_class']!='report_cutoff':continue
            peak_index=max(peak_index,sum(len(b) for v in index.values() for _,b in v))
            peak_head=max(peak_head,sum(len(k.encode())+32 for k in heads))  # serialized digest payload, not Python object RAM
            for case in sorted(index):
                rows=index[case]
                other=next((r for r in visible if r[0]['obligation_id']!=case),None)
                source_hash=heads[case].copy().hexdigest()
                for variant in VARIANTS:
                    bad=mutate(rows,variant,other)
                    full_n,full_b=counts(visible);idx_n,idx_b=counts(bad)
                    t=time.perf_counter();truth=project(case,[r for r in visible if r[0]['obligation_id']==case]);elapsed['full']+=time.perf_counter()-t
                    t=time.perf_counter();raw=project(case,bad);elapsed['unverified']+=time.perf_counter()-t
                    t=time.perf_counter();observed_hash=fingerprint(bad);fallback=observed_hash!=source_hash
                    reconstruct=[r for r in visible if r[0]['obligation_id']==case] if fallback else bad
                    checked=project(case,reconstruct);elapsed['verified']+=time.perf_counter()-t
                    answers={'full':(truth,full_n,full_b),'unverified':(raw,idx_n,idx_b),'verified':(checked,idx_n+full_n*int(fallback),idx_b+full_b*int(fallback))}
                    hit={p:dict(projection=sha(blob(v)),rows=n,bytes=b,correct=v==truth) for p,(v,n,b) in answers.items()}
                    for p,h in hit.items():totals[variant,p].update(rows=h['rows'],bytes=h['bytes'],correct=int(h['correct']),queries=1)
                    receipts.append(dict(seed=seed,day=e['day'],cutoff=pos,case=case,variant=variant,expected_hash=source_hash,observed_hash=observed_hash,fallback=fallback,policies=hit))
                    assert time.perf_counter()-start<120 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<1024**2
        overhead[seed]=dict(ingest_rows=ingested_rows,ingest_bytes=ingested_bytes,peak_index_payload_bytes=peak_index,peak_head_digest_payload_bytes=peak_head)
    output.mkdir(parents=True,exist_ok=True);raw=blob(receipts);(output/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    m=dict(receipt_sha256=sha(raw),rows=len(receipts),elapsed=dict(elapsed),overhead=overhead,
           totals={f'{v}/{p}':dict(c) for (v,p),c in sorted(totals.items())},wall_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (output/'timing.json').write_text(json.dumps(m,indent=2)+'\n');print(m)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();run(a.source,a.output)
