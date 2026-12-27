"""Paired workload timing with one shared decoded history and rotated arm order."""
import collections, hashlib, json, resource, sys, time
import pyarrow.parquet as pq
from x391_mrcr import key, query, matches, receipt

ARMS=('scan','lazy','full','adaptive')
MIXES=(1,4,16); BUDGETS=(1,4,16,18)

def source_keys(ms):
    return {v for i in range(1,len(ms)-2) if ms[i]['role']=='user' and ms[i+1]['role']=='assistant' and (v:=key(ms[i]['content'])) and not v.startswith('song about ')}

def traces(ms, parsed):
    if not parsed:return {str(m):[None]*18 for m in MIXES}
    prefix,n,k=parsed;keys=source_keys(ms)
    alt=sorted(keys-{k},key=lambda v:(hashlib.sha256(v.encode()).hexdigest(),v))
    miss=k+' [absent]'
    while miss in keys:miss+=' [absent]'
    out={}
    for m in MIXES:
        choices=[k]+alt[:m-1]
        qs=[(k,n)]
        for j in range(1,16):
            v=choices[j%len(choices)];qs.append((v,1+j%4 if v==k else 1))
        qs.extend([(k,len(ms)+1),(miss,1)])
        out[str(m)]=qs
    return out

def full_index(ms):
    p=collections.defaultdict(list)
    for i in range(1,len(ms)-2):
        if ms[i]['role']=='user' and ms[i+1]['role']=='assistant':
            v=key(ms[i]['content'])
            if v and not v.startswith('song about '):p[v].append(i+1)
    return p

def run(ms, qs, prefix, arm):
    p={};seen=set();built=False; results=[]; timings={};indices={};peak=0
    t=time.process_time()
    for j,q in enumerate(qs):
        if q is None:r=None
        else:
            k,n=q
            if arm=='full' and not built:p=full_index(ms);built=True
            elif arm=='lazy' and k not in p:p[k]=list(matches(ms,k))
            elif arm=='adaptive' and not built:
                if k not in seen and len(seen)>=3:p=full_index(ms);built=True
                elif k in seen and k not in p:p[k]=list(matches(ms,k))
                seen.add(k)
            if built or k in p:
                items=p.get(k,[]);i=items[n-1] if 0<n<=len(items) else None
            else:i=next((i for c,i in enumerate(matches(ms,k),1) if c==n),None)
            r=receipt(ms,i,prefix)
        results.append(r)
        if j+1 in BUDGETS:
            timings[str(j+1)]=time.process_time()-t
            s=time.process_time()
            indices[str(j+1)]=len(json.dumps(p,separators=(',',':')).encode()) if p else 0
            peak=max(peak,indices[str(j+1)])
            t+=time.process_time()-s
    return results,timings,indices,peak

def main(src,out):
    start=time.process_time();common=0;raw=0;rows=[];excluded=0;idx=-1
    tm=collections.defaultdict(collections.Counter);size=collections.defaultdict(collections.Counter);peak=collections.Counter();blocks=collections.defaultdict(collections.Counter);distinct=collections.Counter()
    it=iter(pq.ParquetFile(src).iter_batches(batch_size=4,columns=['prompt']))
    while True:
        t=time.process_time()
        try: batch=next(it).to_pylist()
        except StopIteration:break
        common+=time.process_time()-t
        for row in batch:
            idx+=1;t=time.process_time()
            ms=json.loads(row['prompt']);parsed=query(ms[-1]['content'])
            if parsed and parsed[2].startswith('song about '):
                excluded+=1;common+=time.process_time()-t;continue
            tr=traces(ms,parsed);raw+=len(row['prompt'].encode());common+=time.process_time()-t
            result={'row':idx,'traces':{}}
            prefix=parsed[0] if parsed else ''
            for m,qs in tr.items():
                distinct[m]+=len({q[0] for q in qs[:16] if q})
                dest={};result['traces'][m]=dest
                for rep in range(2):
                    shift=(idx+int(m)+rep)%4;order=ARMS[shift:]+ARMS[:shift]
                    if rep:order=order[::-1]
                    for a in order:
                        rr,tt,ii,pk=run(ms,qs,prefix,a)
                        ident=f'{m}:{rep}:{a}'
                        tm[ident].update(tt);size[ident].update(ii);peak[ident]+=pk
                        blocks[f'{idx//8}:{ident}'].update(tt)
                        dest[f'{rep}:{a}']=rr
            rows.append(result)
    total=time.process_time()-start
    json.dump({'rows':rows,'common_cpu':common,'combined_cpu':total,'retrieval_cpu':tm,'logical_index_bytes':size,'logical_sum_peaks':peak,'block_cpu':blocks,'distinct_sum':distinct,'excluded_songs':excluded,'raw_prompt_bytes':raw,'rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},open(out,'w'))
if __name__=='__main__':main(*sys.argv[1:])
