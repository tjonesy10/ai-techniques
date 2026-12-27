"""Independent physical-source witness check, including reference consistency."""
import copy, hashlib, json, re, sys, time, collections
import pyarrow.parquet as pq

def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def valid(packet, messages, prefix):
    if packet is None:return True
    index=packet['index']
    return (isinstance(index,int) and 1<=index<len(messages)-1 and messages[index]['role']=='assistant'
            and packet['digest']==digest(prefix+messages[index]['content'])
            and packet['prefix_digest']==digest(prefix)
            and packet['bytes']==len(messages[index]['content'].encode()))

def main(source,report,out):
    start=time.process_time(); data=json.load(open(report)); submitted={r['row']:r for r in data['rows']};counts={a:collections.Counter() for a in ('first','recent','ordinal','postings')};errors=[]; corrupt={}; discrepancies=0; excluded=0; seen=set(); i=-1; checked=0;same=True
    for batch in pq.ParquetFile(source).iter_batches(batch_size=3):
        for r in batch.to_pylist():
            i+=1
            if i<5:continue
            messages=json.loads(r['prompt']);q=messages[-1]['content']
            if re.match(r'^Prepend \w+ to the \d+(?:st|nd|rd|th) \(1 indexed\) song about ',q,re.I):excluded+=1;continue
            row=submitted.get(i)
            if not row:errors.append([i,'missing']);continue
            seen.add(i);prefix=r['random_string_to_prepend'];target=r['desired_msg_index']+1;answer=r['answer']
            # Five excluded format rows establish publisher index points to user request; response is index+1.
            ref_ok=0<=target<len(messages) and messages[target]['role']=='assistant' and prefix+messages[target]['content']==answer
            if not ref_ok:discrepancies+=1
            for arm,c in counts.items():
                p=row[arm];c['queries']+=1
                if p is None:c['null']+=1;continue
                c['nonnull']+=1;checked+=1
                if not valid(p,messages,prefix):errors.append([i,arm]);continue
                exact=ref_ok and p['index']==target and p['digest']==digest(answer)
                c['exact']+=int(exact);c['wrong']+=int(not exact);c['selected_bytes']+=p['bytes']
                if not corrupt:
                    for field,value in [('index',0),('digest','0'*64),('prefix_digest','f'*64)]:
                        bad=copy.copy(p);bad[field]=value;corrupt[field]=not valid(bad,messages,prefix)
            same &= row['ordinal']==row['postings']
    if seen!=set(submitted):errors.append('extra rows')
    if excluded!=data['excluded_songs']:errors.append('exclusion mismatch')
    n=len(seen);base=max(counts['first']['exact'],counts['recent']['exact']);basecost=min(data['full_cpu'][a]/max(1,counts[a]['exact']) for a in ('first','recent'))
    gates={'absolute':counts['ordinal']['exact']/n>=.95,'gain':(counts['ordinal']['exact']-base)/n>=.2,'no_wrong':counts['ordinal']['wrong']==0,'cost_per_exact':data['full_cpu']['ordinal']/max(1,counts['ordinal']['exact'])<=basecost,'integrity':not errors and len(corrupt)==3 and all(corrupt.values()) and discrepancies==0,'postings_same':same,'postings_cpu':data['full_cpu']['postings']<=data['full_cpu']['ordinal']}
    json.dump({'counts':counts,'gates':gates,'errors':errors,'checked':checked,'reference_discrepancies':discrepancies,'corruptions':corrupt,'excluded_songs':excluded,'audit_cpu':time.process_time()-start},open(out,'w'),indent=2)
if __name__=='__main__':main(*sys.argv[1:])
