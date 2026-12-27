"""Independent verification of source identities and generated query traces."""
import collections, copy, hashlib, json, re, statistics, sys
import pyarrow.parquet as pq
ARMS=('scan','lazy','full','adaptive'); MIXES=('1','4','16')
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def norm(s):return ' '.join(s.casefold().split())
def check(p,ms,prefix,expected):
    if p is None:return expected is None
    i=p['index']
    return i==expected and 0<=i<len(ms) and ms[i]['role']=='assistant' and p['digest']==sha(prefix+ms[i]['content']) and p['prefix_digest']==sha(prefix) and p['bytes']==len(ms[i]['content'].encode())
def main(src,report,out):
    d=json.load(open(report));rows={r['row']:r['traces'] for r in d['rows']};seen=set();idx=-1;excluded=0;bad=[];discrep=0;corrupt={};equal=True;verified=0;counts=collections.defaultdict(collections.Counter)
    for batch in pq.ParquetFile(src).iter_batches(batch_size=4):
        for r in batch.to_pylist():
            idx+=1;ms=json.loads(r['prompt'])
            m=re.fullmatch(r'Prepend (\w+) to the (\d+)(?:st|nd|rd|th) \(1 indexed\) (.+)\. Do not include any other text in your response\.',ms[-1]['content'].strip(),re.I)
            if m and norm(m[3]).startswith('song about '):excluded+=1;continue
            seen.add(idx)
            prefix=r['random_string_to_prepend'];ref=r['desired_msg_index']+1
            if not(0<=ref<len(ms) and ms[ref]['role']=='assistant' and prefix+ms[ref]['content']==r['answer']):discrep+=1
            postings=collections.defaultdict(list)
            for i in range(1,len(ms)-2):
                u,v=ms[i:i+2]
                if u['role']!='user' or v['role']!='assistant':continue
                s=norm(u['content'])
                if not s.startswith('write '):continue
                s=s[6:]
                if s.startswith('a '):s=s[2:]
                elif s.startswith('an '):s=s[3:]
                if ' about ' in s and not s.startswith('song about '):postings[s].append(i+1)
            if m:
                k=norm(m[3]);ordinal=int(m[2]);p=postings[k]
                if not(0<ordinal<=len(p) and p[ordinal-1]==ref):discrep+=1
                alternatives=sorted(set(postings)-{k},key=lambda v:(sha(v),v))
            for mix in MIXES:
                exp=[ref]
                if m:
                    ids=[k]+alternatives[:int(mix)-1]
                    for j in range(1,16):
                        ident=ids[j%len(ids)];n=j%4+1 if ident==k else 1
                        ps=postings[ident];exp.append(ps[n-1] if n<=len(ps) else None)
                else:exp.extend([None]*15)
                exp.extend([None,None])
                if idx not in rows or mix not in rows[idx]:bad.append([idx,mix,'missing']);continue
                dat=rows[idx][mix];base=dat.get('0:scan')
                for rep in range(2):
                    for a in ARMS:
                        ident=f'{mix}:{rep}:{a}';ps=dat.get(f'{rep}:{a}')
                        if ps is None or len(ps)!=18:bad.append([idx,ident,'missing']);continue
                        equal &= ps==base
                        c=counts[ident]
                        for j,(p,target) in enumerate(zip(ps,exp)):
                            ok=check(p,ms,prefix,target);c['queries']+=1
                            c['official_exact']+=int(j==0 and ok)
                            c['exact']+=int(ok and target is not None)
                            c['correct_null']+=int(ok and target is None)
                            c['wrong']+=int(p is not None and not ok)
                            c['false_null']+=int(p is None and target is not None)
                            c['bytes']+=p['bytes'] if p else 0
                            if ok and p is not None:
                                verified+=1
                                if not corrupt:
                                    for f,v in [('index',0),('digest','0'*64),('prefix_digest','f'*64)]:
                                        b=copy.copy(p);b[f]=v;corrupt[f]=not check(b,ms,prefix,target)
    if seen!=set(rows) or excluded!=d['excluded_songs']:bad.append('coverage')
    cpu=d['retrieval_cpu'];shared=d['common_cpu']/3
    full={k:{b:v+shared for b,v in vals.items()} for k,vals in cpu.items()}
    gate={'official':all(c['official_exact']/len(seen)>=.95 for c in counts.values()),'equal':equal,'integrity':not bad and not discrep and all(not c['wrong'] and not c['false_null'] for c in counts.values()) and len(corrupt)==3 and all(corrupt.values())}
    for rep in range(2):
        gate[f'single:{rep}']=all(full[f'{m}:{rep}:adaptive']['1']<=1.1*full[f'{m}:{rep}:scan']['1'] for m in MIXES)
        gate[f'best:{rep}']=all(full[f'{m}:{rep}:adaptive']['16']<=1.2*min(full[f'{m}:{rep}:{a}']['16'] for a in ARMS[:-1]) for m in MIXES)
        gate[f'savings:{rep}']=all(cpu[f'{m}:{rep}:adaptive']['16']<=.8*cpu[f'{m}:{rep}:scan']['16'] for m in ('1','4'))
        gate[f'index:{rep}']=d['logical_index_bytes'][f'1:{rep}:adaptive']['16']<=.05*d['logical_index_bytes'][f'1:{rep}:full']['16']
    med={}
    for m in MIXES:
        for rep in range(2):
            for a in ARMS[1:]:
                suffix=f':{m}:{rep}:scan'
                ratios=[d['block_cpu'][k[:-len('scan')]+a]['16']/max(1e-12,v['16']) for k,v in d['block_cpu'].items() if k.endswith(suffix)]
                med[f'{m}:{rep}:{a}']=statistics.median(ratios)
    json.dump({'counts':counts,'gates':gate,'histories':len(seen),'excluded':excluded,'errors':bad,'verified':verified,'corruptions':corrupt,'reference_discrepancies':discrep,'shared_cpu_each_trace':shared,'common_inclusive_cpu':full,'median_paired_block_ratio_to_scan':med},open(out,'w'),indent=2)
if __name__=='__main__':main(*sys.argv[1:])
