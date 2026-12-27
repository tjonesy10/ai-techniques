"""Repeat scoped exact memory requests; timing in isolated processes."""
import collections, json, resource, sys, time
import pyarrow.parquet as pq
from x391_mrcr import query, matches, key, receipt

BUDGETS=(1,2,4,8,16)

def main(path,arm,out):
    start=time.process_time(); times=collections.Counter(); sizes=collections.Counter()
    rows=[]; excluded=0; idx=-1; raw=0
    for batch in pq.ParquetFile(path).iter_batches(batch_size=4,columns=['prompt']):
        for r in batch.to_pylist():
            idx+=1; ms=json.loads(r['prompt']); parsed=query(ms[-1]['content'])
            if parsed and parsed[2].startswith('song about '):excluded+=1;continue
            raw+=len(r['prompt'].encode()); results=[]; postings=None; index_size=None
            t=time.process_time()
            for j in range(16):
                if not parsed:p=None
                else:
                    prefix,ordinal,k=parsed
                    n=ordinal if j==0 else ((j-1)%8)+1
                    if arm=='scan' or (arm=='adaptive' and j==0):
                        i=next((i for c,i in enumerate(matches(ms,k),1) if c==n),None)
                    else:
                        if postings is None:
                            if arm=='full':
                                postings=collections.defaultdict(list)
                                for i in range(1,len(ms)-2):
                                    if ms[i]['role']=='user' and ms[i+1]['role']=='assistant':
                                        v=key(ms[i]['content'])
                                        if v:postings[v].append(i+1)
                            else:postings={k:list(matches(ms,k))}
                        items=postings.get(k,[])
                        i=items[n-1] if 0<n<=len(items) else None
                    p=receipt(ms,i,prefix)
                results.append(p)
                if j+1 in BUDGETS:
                    times[j+1]+=time.process_time()-t
                    # Charge measurement overhead to residual, not prefix retrieval.
                    s=time.process_time()
                    if postings is not None and index_size is None:index_size=len(json.dumps(postings,separators=(',',':')).encode())
                    sizes[j+1]+=index_size or 0
                    t+=time.process_time()-s
            rows.append({'row':idx,'receipts':results})
    total=time.process_time()-start; common=max(0,total-times[16])
    json.dump({'rows':rows,'arm':arm,'full_cpu':{k:common+v for k,v in times.items()},'retrieval_cpu':times,'common_cpu':common,'index_bytes':sizes,'raw_prompt_bytes':raw,'excluded_songs':excluded,'rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},open(out,'w'))
if __name__=='__main__':main(*sys.argv[1:])
