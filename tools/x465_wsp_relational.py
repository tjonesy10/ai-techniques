import collections,gzip,hashlib,json,random,resource,sys,time
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from runtime.wsp_horn import direct,compile_rules,run,label
from runtime.wsp_relational import parse,compile_sparse,run_sparse
HASHES=('34281c119af707a0f13878a1938c3522750852869ae897a5a0ee3a5b97cc0ff4','2d94b734fd431bf1ccc780ba3ca56a8bbe190e640f5dc062f764520019e534de')
PREFIX=('RelNeg-OWA','RelNoneg-OWA')
def sha(b):return hashlib.sha256(b).hexdigest()
def dg(atoms,trace):
    return [sha(np.array([a in state for a in atoms],dtype=np.uint8).tobytes()) for state in trace]
def ndg(trace):
    return [sha(row.astype(np.uint8).tobytes()) for row in trace]
def select(root):
    for name,h in zip(('dev','test'),HASHES):assert sha((root/(name+'.parquet')).read_bytes())==h
    cols=['id','theory','question','answer','QDep','config'];dev=set(pq.read_table(root/'dev.parquet',columns=['id'])['id'].to_pylist());groups=collections.defaultdict(list)
    for batch in pq.ParquetFile(root/'test.parquet').iter_batches(columns=cols,batch_size=4096):
        for x in batch.to_pylist():
            if x['config']=='depth-5' and x['id'].startswith(PREFIX) and x['id'] not in dev:groups[x['id']].append(x)
    rng=random.Random(4652026)
    return [(k,groups[k]) for p in PREFIX for k in rng.sample(sorted(k for k in groups if k.startswith(p)),60)]
def main(src,d):
    d.mkdir(parents=True,exist_ok=True);st=time.process_time();wall=time.perf_counter();cases=select(src);load=time.process_time()-st
    rows=[];scores=collections.Counter();deep=collections.Counter();times=collections.Counter();sizes=collections.Counter()
    for key,qs in cases:
        t=qs[0]['theory'];assert all(x['theory']==t for x in qs)
        r=dict(id=key,source_hash=sha(t.encode()),questions=len(qs),gold=[x['answer'] for x in qs],depth=[x['QDep'] for x in qs])
        scores['questions']+=len(qs);deep['questions']+=sum(x['QDep']>=3 for x in qs)
        b=time.process_time()
        try:atoms,facts,rules,queries=parse(t,[x['question'] for x in qs])
        except ValueError:r['hold']=True;rows.append(r);continue
        times['parse']+=time.process_time()-b;scores['supported']+=1
        b=time.process_time();reference=direct(facts,rules);times['direct']+=time.process_time()-b
        r.update(hold=False,atoms=len(atoms),rules=len(rules),trace=dg(atoms,reference),pred={},interventions={})
        sizes['atoms']+=len(atoms);sizes['rules']+=len(rules);sizes['adaptive_loops']+=len(reference)-1
        for dtype in (np.float32,np.float16):
            b=time.process_time();w=compile_rules(atoms,rules,dtype);times['compile_'+str(np.dtype(dtype))]+=time.process_time()-b
            sizes['bytes_'+str(np.dtype(dtype))]+=sum(a.nbytes for a in (w.read,w.bias,w.write))
            b=time.process_time();tr=run(w,atoms,facts);times['run_'+str(np.dtype(dtype))]+=time.process_time()-b
            assert np.all((tr==0)|(tr==1)) and ndg(tr)==r['trace']
            b=time.process_time();sw=compile_sparse(atoms,rules,dtype);times['sparse_compile_'+str(np.dtype(dtype))]+=time.process_time()-b
            sizes['sparse_bytes_'+str(np.dtype(dtype))]+=sw.nbytes
            b=time.process_time();sr=run_sparse(sw,atoms,facts);times['sparse_run_'+str(np.dtype(dtype))]+=time.process_time()-b
            assert np.all((sr==0)|(sr==1)) and ndg(sr)==r['trace']

        for m,idx in [('fact',0),('fixed1',1),('fixed2',2),('fixed4',4),('adaptive',len(reference)-1)]:
            pred=[label(reference[min(idx,len(reference)-1)],a) for a in queries];r['pred'][m]=pred
            scores[m]+=sum(x==y for x,y in zip(pred,r['gold']));deep[m]+=sum(x==y and z>=3 for x,y,z in zip(pred,r['gold'],r['depth']))
        for name,ff,rr in [('dropfact',facts-{min(facts)} if facts else facts,rules),('droprule',facts,rules[1:])]:
            expected=direct(ff,rr);actual=run(compile_rules(atoms,rr),atoms,ff);assert np.all((actual==0)|(actual==1)) and ndg(actual)==dg(atoms,expected)
            assert ndg(run_sparse(compile_sparse(atoms,rr),atoms,ff))==dg(atoms,expected)
            pred=[label(expected[-1],a) for a in queries];r['interventions'][name]=dict(digest=dg(atoms,expected),pred=pred,changed=sum(x!=y for x,y in zip(pred,r['pred']['adaptive'])))
            sizes['mutation_traces']+=1;sizes['mutation_changed']+=r['interventions'][name]['changed']
        rows.append(r)
    raw=(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n').encode();(d/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    (d/'score.json').write_text(json.dumps(dict(scores=dict(scores),deep=dict(deep),times=dict(times),sizes=dict(sizes),source_hashes=HASHES,cases=len(rows),receipt_sha256=sha(raw),load_cpu_s=load,cpu_s=time.process_time()-st,wall_s=time.perf_counter()-wall,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
