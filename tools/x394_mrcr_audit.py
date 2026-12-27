"""Auditor reads immutable publisher coordinates, not candidate grammar."""
import collections, copy, hashlib, json, re, sys
import pyarrow.parquet as pq
ARMS=('literal','query_extended','both_extended')
POS=('original','query','history','both')
NEG=('missing','disjunctive','bad_suffix','impossible','absent')
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def valid(p,ms,prefix,ref):
    if p is None:return ref is None
    i=p['index']
    return i==ref and 0<=i<len(ms) and ms[i]['role']=='assistant' and p['digest']==sha(prefix+ms[i]['content']) and p['prefix_digest']==sha(prefix) and p['bytes']==len(ms[i]['content'].encode())
def main(src,report,out):
    d=json.load(open(report));rows={r['row']:r['cases'] for r in d['rows']};counts=collections.defaultdict(collections.Counter)
    idx=-1;excluded=0;seen=set();errors=[];verified=0;corrupt={}
    for batch in pq.ParquetFile(src).iter_batches(batch_size=4):
        for r in batch.to_pylist():
            idx+=1;ms=json.loads(r['prompt']);final=ms[-1]['content']
            # Exclusion determined independently from phrase after index marker.
            tail=final.split('(1 indexed) ',1)[-1].casefold()
            if tail.startswith('song about '):excluded+=1;continue
            seen.add(idx);ref=r['desired_msg_index']+1;prefix=r['random_string_to_prepend']
            if not(0<=ref<len(ms) and ms[ref]['role']=='assistant' and prefix+ms[ref]['content']==r['answer']):errors.append([idx,'publisher'])
            if idx not in rows:errors.append([idx,'missing']);continue
            for c in POS+NEG:
                target=ref if c in POS else None
                for a in ARMS:
                    p=rows[idx][c][a];ok=valid(p,ms,prefix,target);counter=counts[f'{a}:{c}']
                    counter['total']+=1;counter['exact']+=int(ok and target is not None);counter['correct_null']+=int(ok and target is None);counter['wrong']+=int(p is not None and not ok);counter['false_null']+=int(p is None and target is not None)
                    if ok and p is not None:
                        verified+=1
                        if not corrupt:
                            for field,value in [('index',0),('digest','0'*64),('prefix_digest','f'*64)]:
                                bad=copy.copy(p);bad[field]=value;corrupt[field]=not valid(bad,ms,prefix,target)
    if seen!=set(rows) or excluded!=d['excluded']:errors.append('coverage')
    b='both_extended';n=len(seen)
    g={c:counts[f'{b}:{c}']['exact']/n>=.95 for c in POS}
    g['no_wrong']=all(not counts[f'{b}:{c}']['wrong'] for c in POS+NEG)
    g['gain']=sum(counts[f'{b}:{c}']['exact']-counts[f'literal:{c}']['exact'] for c in POS[1:])/(3*n)>=.3
    g['audit']=not errors and len(corrupt)==3 and all(corrupt.values())
    g['cpu']=d['full_cpu'][b]<=3*d['full_cpu']['literal']
    json.dump({'counts':counts,'gates':g,'histories':n,'excluded':excluded,'verified':verified,'corruptions':corrupt,'errors':errors},open(out,'w'),indent=2)
if __name__=='__main__':main(*sys.argv[1:])
