"""Run a source-admitted recurrent specialist against ordinary lookup."""
import copy,hashlib,json,resource,sys,tempfile,time,os,multiprocessing
from pathlib import Path
from runtime import spdx_specialist as rt

def cohort(rows):
    ids=set().union(*[set(d) for d in rows.values()])
    c=set(ids)
    for k in ids:
        c.update([k[:-1],k+'!'])
        for i,ch in enumerate(k):
            if ch.isalpha():
                c.add(k[:i]+ch.swapcase()+k[i+1:]);break
    return sorted(c)
def child(path,body,phase):
    db=rt.connect(path)
    rt.publish(db,rt.Checked(body),phase)
def run(root,out,reverse):
    start=time.perf_counter();cpu=time.process_time();versions=list(rt.PINS);maps={};raws={};sources={};acq={}
    for v in versions:
        t=time.process_time();raw=(root/(v+'.json')).read_bytes();raws[v]=raw;sources[v]=rt.sha(raw)
        maps[v]=rt.acquire(v,raw,sources[v]);acq[v]=time.process_time()-t
    queries=cohort(maps);records=[];controls=[];metadata=[];timings={};hist=[];stats={'wrong_stale':0,'queries':0,'exits':0,'mutants':0,'stale':0,'unchanged':0,'changed':0}
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'worker.db';db=rt.connect(path);rt.setup(db);prev=None;prevbank=None
        for v in versions:
            t=time.process_time();rows=dict(maps[v]);direct_build=time.process_time()-t
            t=time.process_time();bank=rt.compile_bank(v,sources[v],rows);build=time.process_time()-t
            metadata.append(dict(version=v,source=sources[v],bank=bank.identity,structure=bank.structure,
                                 prefixes=len(bank.prefixes),rows=len(rows),weight_array_bytes=bank.size))
            # Independently regenerated in audit; no mutation accepted based only on self digest.
            t=time.process_time();direct={q:rows.get(q) for q in (reversed(queries) if reverse else queries)};direct_time=time.process_time()-t
            t=time.process_time();pred={q:bank.lookup(q) for q in (reversed(queries) if reverse else queries)};recurrent=time.process_time()-t
            assert direct==pred
            assert rt.advance(db,rt.binding(prevbank) if prevbank else None,rt.binding(bank))
            if prev:
                old=maps[prev]
                stable=sorted(k for k in old.keys()&rows.keys() if old[k]==rows[k])[:16]
                changed=sorted(k for k in old.keys()|rows.keys() if old.get(k)!=rows.get(k))[:16]
                for kind,keys in [('same',stable),('change',changed)]:
                    for q in keys:
                        p=rt.proposal(prevbank,'query:'+q,q,old.get(q))
                        checked=rt.check(p,prevbank,old,'query:'+q,q);assert checked
                        disposition,_=rt.publish(db,checked);assert disposition=='stale'
                        saved=db.execute('SELECT body FROM receipts WHERE v=? AND request=?',(prev,'query:'+q)).fetchone()
                        assert saved and json.loads(saved[0])['proposal']==p
                        hist.append([prev,v,kind,q,disposition,rt.digest(p['answer']),rt.digest(rows.get(q))])
                        stats['stale']+=1;stats['unchanged' if kind=='same' else 'changed']+=1
            t=time.process_time()
            for q in (reversed(queries) if reverse else queries):
                req='query:'+q;p=rt.proposal(bank,req,q,pred[q]);checked=rt.check(p,bank,rows,req,q)
                assert checked
                status,rc=rt.publish(db,checked);assert status=='first'
                # Store only digest of metadata result, not original source text.
                old=maps[versions[0]].get(q);stats['wrong_stale']+=int(old!=direct[q]);stats['queries']+=1
                records.append([v,q,rt.digest(direct[q]),rt.digest(pred[q]),rt.digest(old),rt.sha(rc.encode())])
            # one pair of actual exits in each release: stable, current request.
            crashq=sorted(rows)[0]
            for phase,exitcode in [('before',71),('after',72)]:
                req='crash:'+phase;p=rt.proposal(bank,req,crashq,rows[crashq]);checked=rt.check(p,bank,rows,req,crashq);assert checked
                process=multiprocessing.get_context('fork').Process(target=child,args=(path,checked.body,phase));process.start();process.join(10)
                if process.is_alive():process.kill();process.join();raise RuntimeError('child timeout')
                assert process.exitcode==exitcode
                status,receipt=rt.publish(db,checked)
                assert status==('first' if phase=='before' else 'replay')
                assert rt.publish(db,checked)==('replay',receipt)
                controls.append([v,phase,process.exitcode,status,rt.sha(receipt.encode())]);stats['exits']+=1
            req='query:'+crashq;p=rt.proposal(bank,req,crashq,rows[crashq]);checked=rt.check(p,bank,rows,req,crashq)
            assert rt.publish(db,checked)[0]=='replay'
            # same valid binding, different legitimate query/answer but reused identity.
            other=sorted(rows)[1];conflict=rt.check(rt.proposal(bank,req,other,rows[other]),bank,rows,req,other)
            assert rt.publish(db,conflict)[0]=='conflict'
            controls.append([v,'conflict',True]);stats['mutants']+=1
            for label,value in [('version','bad'),('source','0'*64),('bank','f'*64),('query','!'),('answer',None),('request','else')]:
                p2=copy.deepcopy(p)
                if label in ['version','source','bank']:p2['binding'][['version','source','bank'].index(label)]=value
                else:p2[label]=value
                assert rt.check(p2,bank,rows,req,crashq) is None
                controls.append([v,label,True,rt.digest(p2)]);stats['mutants']+=1
            for i,label in enumerate(('current-version','current-source','current-bank')):
                bad=rt.binding(bank);bad[i]='bad'
                assert rt.advance(db,rt.binding(bank),bad)
                assert rt.publish(db,checked)==('stale',None)
                assert rt.advance(db,bad,rt.binding(bank))
                controls.append([v,label,True]);stats['mutants']+=1
            wrong=bytearray(raws[v]);wrong[-2]^=1
            for label,raw,version in [('bitflip',wrong,v),('other-source',raws[versions[(versions.index(v)+1)%3]],v),('wrong-version',raws[v],'wrong')]:
                try:rt.acquire(version,raw,rt.sha(raw))
                except ValueError:controls.append([v,label,True]);stats['mutants']+=1
                else:raise AssertionError(label)
            timers=time.process_time()-t
            timings[v]=dict(acquisition_cpu=acq[v],direct_build_cpu=direct_build,direct_query_cpu=direct_time,bank_build_cpu=build,bank_query_cpu=recurrent,
                            publication_including_controls_cpu=timers,direct_metadata_bytes=len(rt.canon(rows).encode()))
            prev=v;prevbank=bank
        count=db.execute('SELECT COUNT(*) FROM receipts').fetchone()[0]
        assert count==len(queries)*3+6
        db.close()
    canonical=dict(records=sorted(records),controls=sorted(controls),history=sorted(hist),metadata=metadata,stats=stats,stored=count)
    out.write_text(json.dumps(dict(canonical=canonical,digest=rt.digest(canonical),timings=timings,
                                 cpu=time.process_time()-cpu,child_cpu=resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime+resource.getrusage(resource.RUSAGE_CHILDREN).ru_stime,
                                 wall=time.perf_counter()-start,rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
    print(stats,'wall',time.perf_counter()-start)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]=='reverse')
