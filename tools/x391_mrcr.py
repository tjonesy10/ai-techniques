"""Bounded MRCR exact request co-reference; no model inference."""
import collections, hashlib, json, re, time, resource, sys
import pyarrow.parquet as pq

def norm(s):
    return ' '.join(s.lower().split())

def key(s):
    m=re.fullmatch(r'write (?:a |an )?(.+ about .+)', norm(s))
    return m[1] if m else None

def query(s):
    m=re.fullmatch(r'Prepend ([A-Za-z0-9]+) to the (\d+)(?:st|nd|rd|th) \(1 indexed\) (.+)\. Do not include any other text in your response\.', s.strip(), flags=re.I)
    return (m[1], int(m[2]), norm(m[3])) if m else None

def matches(messages,k):
    for i in range(1,len(messages)-2):
        if messages[i]['role']=='user' and messages[i+1]['role']=='assistant' and key(messages[i]['content'])==k:
            yield i+1

def receipt(messages,i,prefix):
    if i is None:return None
    return {'index':i,'digest':hashlib.sha256((prefix+messages[i]['content']).encode()).hexdigest(),'bytes':len(messages[i]['content'].encode()),'prefix_digest':hashlib.sha256(prefix.encode()).hexdigest()}

def main(path,out):
    common=0; timings=collections.Counter(); secondary=collections.Counter(); rows=[]; storage=raw=0; excluded=0; start=time.process_time()
    pf=pq.ParquetFile(path)
    for batch in pf.iter_batches(batch_size=4,columns=['prompt']):
        for r in batch.to_pylist():
            idx=main.row;main.row+=1
            if idx<5: continue
            t=time.process_time(); messages=json.loads(r['prompt']); parsed=query(messages[-1]['content']); common+=time.process_time()-t
            if parsed and parsed[2].startswith('song about '):excluded+=1;continue
            raw+=len(r['prompt'].encode())
            result={'row':idx}
            if not parsed:
                result.update({a:None for a in ('first','recent','ordinal','postings')});rows.append(result);continue
            prefix,n,k=parsed
            for arm in ('first','recent','ordinal'):
                t=time.process_time()
                if arm=='first': i=next(matches(messages,k),None)
                elif arm=='recent':
                    i=None
                    for i in matches(messages,k):pass
                else:
                    i=next((i for j,i in enumerate(matches(messages,k),1) if j==n),None)
                result[arm]=receipt(messages,i,prefix);timings[arm]+=time.process_time()-t
            t=time.process_time(); post=collections.defaultdict(list)
            for i in range(1,len(messages)-2):
                if messages[i]['role']=='user' and messages[i+1]['role']=='assistant':
                    v=key(messages[i]['content'])
                    if v:post[v].append(i+1)
            items=post.get(k,[])
            result['postings']=receipt(messages,items[n-1] if 0<n<=len(items) else None,prefix)
            build=time.process_time()-t;timings['postings']+=build
            storage+=len(json.dumps(post,separators=(',',':')).encode())
            t=time.process_time()
            a=next(matches(messages,k),None);b=None
            for b in matches(messages,k):pass
            secondary['scan']+=time.process_time()-t
            t=time.process_time();c=items[0] if items else None;d=items[-1] if items else None
            secondary['postings']+=build+time.process_time()-t
            if (a,b)!=(c,d):raise ValueError('secondary mismatch')
            rows.append(result)
    total=time.process_time()-start
    # charge full common overhead, including parquet decoding; exclude secondary/arm work.
    common=max(common,total-sum(timings.values())-secondary['scan']-max(0,secondary['postings']-timings['postings']))
    json.dump({'rows':rows,'common_cpu':common,'arm_cpu':dict(timings),'full_cpu':{a:common+timings[a] for a in ('first','recent','ordinal','postings')},'secondary_cpu':dict(secondary),'raw_prompt_bytes':raw,'logical_postings_bytes':storage,'excluded_songs':excluded,'rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},open(out,'w'))
main.row=0
if __name__=='__main__':main(*sys.argv[1:])
