"""Independent source verification, with no retrieval implementation imports."""
import collections, copy, hashlib, json, re, sys
import pyarrow.parquet as pq
ARMS=('scan','lazy','full','adaptive')
BUDGETS=(1,2,4,8,16)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def norm(s):return ' '.join(s.casefold().split())
def check(p,ms,prefix,target):
    if p is None:return target is None
    i=p['index']
    return i==target and 0<=i<len(ms) and ms[i]['role']=='assistant' and p['digest']==sha(prefix+ms[i]['content']) and p['prefix_digest']==sha(prefix) and p['bytes']==len(ms[i]['content'].encode())
def main(src,root,out):
    data={a:json.load(open(root+'/'+a+'.json')) for a in ARMS}
    submitted={a:{r['row']:r['receipts'] for r in d['rows']} for a,d in data.items()}
    counts={a:{str(b):collections.Counter() for b in BUDGETS} for a in ARMS}
    bad=[]; corrupt={}; discrepancies=0; excluded=0; idx=-1; seen=set(); equal=True; verified=0
    for batch in pq.ParquetFile(src).iter_batches(batch_size=4):
        for r in batch.to_pylist():
            idx+=1;ms=json.loads(r['prompt']); q=ms[-1]['content']
            m=re.fullmatch(r'Prepend (\w+) to the (\d+)(?:st|nd|rd|th) \(1 indexed\) (.+)\. Do not include any other text in your response\.',q.strip(),re.I)
            if m and norm(m[3]).startswith('song about '):excluded+=1;continue
            seen.add(idx)
            ref=r['desired_msg_index']+1;prefix=r['random_string_to_prepend'];answer=r['answer']
            refok=0<=ref<len(ms) and ms[ref]['role']=='assistant' and prefix+ms[ref]['content']==answer
            if not refok:discrepancies+=1
            items=[]
            if m:
                target_key=norm(m[3])
                for i in range(1,len(ms)-2):
                    if ms[i]['role']=='user' and ms[i+1]['role']=='assistant':
                        v=norm(ms[i]['content'])
                        if v in {f'write {target_key}',f'write a {target_key}',f'write an {target_key}'}:items.append(i+1)
            expected=[ref]+[items[n-1] if n<=len(items) else None for n in [((j-1)%8)+1 for j in range(1,16)]]
            if not m: expected=[ref]+[None]*15
            if m and (not 0<int(m[2])<=len(items) or items[int(m[2])-1]!=ref):discrepancies+=1
            equal &= all(submitted[a].get(idx)==submitted['scan'].get(idx) for a in ARMS)
            for a in ARMS:
                ps=submitted[a].get(idx)
                if ps is None or len(ps)!=16:bad.append([idx,a,'missing']);continue
                for j,(p,target) in enumerate(zip(ps,expected)):
                    ok=check(p,ms,prefix,target)
                    if p is not None and ok:verified+=1
                    if p is not None and ok and not corrupt:
                        for f,v in [('index',0),('digest','0'*64),('prefix_digest','f'*64)]:
                            b=copy.copy(p);b[f]=v;corrupt[f]=not check(b,ms,prefix,target)
                    for b in BUDGETS:
                        if j>=b:continue
                        c=counts[a][str(b)];c['queries']+=1
                        c['exact']+=int(ok and target is not None)
                        c['correct_null']+=int(ok and target is None)
                        c['wrong']+=int(p is not None and not ok)
                        c['false_null']+=int(p is None and target is not None)
                        c['selected_bytes']+=p['bytes'] if p else 0
    if any(seen!=set(submitted[a]) or data[a]['excluded_songs']!=excluded for a in ARMS):bad.append('coverage')
    c=counts['adaptive'];f={a:d['full_cpu'] for a,d in data.items()}
    gates={'official':c['1']['exact']/len(seen)>=.95,'equal':equal,'integrity':not bad and discrepancies==0 and all(c['16']['wrong']==c['16']['false_null']==0 for c in counts.values()) and len(corrupt)==3 and all(corrupt.values()),'single_cpu':f['adaptive']['1']<=1.10*f['scan']['1'],'repeated_cpu':f['adaptive']['16']<=.80*f['scan']['16'],'lazy_cpu':f['adaptive']['16']<=1.10*f['lazy']['16']}
    json.dump({'counts':counts,'gates':gates,'verified':verified,'corruptions':corrupt,'errors':bad,'reference_discrepancies':discrepancies,'excluded_songs':excluded,'histories':len(seen)},open(out,'w'),indent=2)
if __name__=='__main__':main(*sys.argv[1:])
