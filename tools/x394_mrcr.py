"""Controlled paraphrase boundary, source coordinate receipts only."""
import collections, json, re, resource, sys, time
import pyarrow.parquet as pq
from x391_mrcr import key, query, norm, receipt
ARMS=('literal','query_extended','both_extended')
CASES=('original','query','history','both','missing','disjunctive','bad_suffix','impossible','absent')
def suffix(n):
    return 'th' if 11<=n%100<=13 else {1:'st',2:'nd',3:'rd'}.get(n%10,'th')
def ext_query(s):
    patterns=[
      r'Prepend ([A-Za-z0-9]+) to the (\d+)(st|nd|rd|th) \(1 indexed\) (.+)\. Do not include any other text in your response\.',
      r'Return only the (\d+)(st|nd|rd|th) (.+), with ([A-Za-z0-9]+) placed before it\.',
      r'With prefix ([A-Za-z0-9]+), retrieve the response to request number (\d+) for (.+)\. Nothing else\.'
    ]
    for j,p in enumerate(patterns):
        m=re.fullmatch(p,s.strip(),re.I)
        if not m:continue
        if j==0:prefix,n,ending,k=m.groups()
        elif j==1:n,ending,k,prefix=m.groups()
        else:prefix,n,k=m.groups();ending=suffix(int(n))
        n=int(n)
        if n>0 and ending.lower()==suffix(n):return prefix,n,norm(k)
    return None
def ext_key(s):
    k=key(s)
    if k:return k
    for p in (r'please compose (.+ about .+) for me\.',r'could you create (.+ about .+)\?',r'i would like you to draft (.+ about .+)\.'):
        m=re.fullmatch(p,norm(s))
        if m:return m[1]
    return None
def historical(ms):
    out=ms.copy()
    wrappers=('Please compose {} for me.','Could you create {}?','I would like you to draft {}.')
    for i in range(1,len(ms)-2):
        if ms[i]['role']=='user' and ms[i+1]['role']=='assistant':
            k=key(ms[i]['content'])
            if k and not k.startswith('song about '):out[i]={**ms[i],'content':wrappers[i%3].format(k)}
    return out
def cases(ms,p):
    if not p:return [(ms,'')]*len(CASES)
    pref,n,k=p; hs=historical(ms)
    def orig(o, ident=k):return f'Prepend {pref} to the {o} (1 indexed) {ident}. Do not include any other text in your response.'
    missing=orig('');disj=orig(f'{n}{suffix(n)} or {n+1}{suffix(n+1)}')
    wrong=orig(f'{n}{"nd" if suffix(n)!="nd" else "st"}')
    absent=k+' [absent]'
    ks={key(m['content']) for m in ms[1:-1] if m['role']=='user'}
    while absent in ks:absent+=' [absent]'
    return [(ms,ms[-1]['content']),(ms,f'Return only the {n}{suffix(n)} {k}, with {pref} placed before it.'),(hs,ms[-1]['content']),(hs,f'With prefix {pref}, retrieve the response to request number {n} for {k}. Nothing else.'),(ms,missing),(ms,disj),(ms,wrong),(ms,orig(f'{len(ms)+1}{suffix(len(ms)+1)}')),(ms,orig(f'{n}{suffix(n)}',absent))]
def lookup(ms,q,arm):
    p=(query if arm=='literal' else ext_query)(q)
    if not p:return None
    prefix,n,k=p;parser=ext_key if arm=='both_extended' else key
    if k.startswith('song about '):return None
    count=0
    for i in range(1,len(ms)-2):
        if ms[i]['role']=='user' and ms[i+1]['role']=='assistant' and parser(ms[i]['content'])==k:
            count+=1
            if count==n:return receipt(ms,i+1,prefix)
    return None
def main(src,out):
    start=time.process_time();common=0;times=collections.Counter();rows=[];excluded=0;idx=-1
    it=iter(pq.ParquetFile(src).iter_batches(batch_size=4,columns=['prompt']))
    while True:
        t=time.process_time()
        try:batch=next(it).to_pylist()
        except StopIteration:break
        common+=time.process_time()-t
        for row in batch:
            idx+=1;t=time.process_time();ms=json.loads(row['prompt']);p=query(ms[-1]['content'])
            if p and p[2].startswith('song about '):excluded+=1;common+=time.process_time()-t;continue
            cs=cases(ms,p);common+=time.process_time()-t
            dest={}
            for j,(history,q) in enumerate(cs):
                shift=(idx+j)%len(ARMS);order=ARMS[shift:]+ARMS[:shift];rr={}
                for a in order:
                    t=time.process_time();rr[a]=lookup(history,q,a);times[a]+=time.process_time()-t
                dest[CASES[j]]=rr
            rows.append({'row':idx,'cases':dest})
    json.dump({'rows':rows,'excluded':excluded,'common_cpu':common,'arm_cpu':times,'full_cpu':{a:common+times[a] for a in ARMS},'combined_cpu':time.process_time()-start,'rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},open(out,'w'))
if __name__=='__main__':main(*sys.argv[1:])
