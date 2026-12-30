"""Synthetic end-to-end integration of recurrent membership and durable receipts."""
from collections import Counter
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import re
import resource
import sys
import tempfile
import time

import numpy as np
from runtime.clarification_ledger import sign
from runtime.clarification_receipts import ReceiptLedger,digest
from tools.x528_regex_semantic import compile_regex
from tools import x531_regex_recurrent_bank as bank

KEY=b'X535 fixture only'


def candidate_patterns(i):
    a,b=chr(97+i),chr(97+i+1)
    return a,[a+'*',a+'+',f'({a}|{b})*',f'({a}|{b})+',a+'*'+b+'*']


def compute(snap,m):
    ident,patterns,evidence=snap
    words=[w for w,_ in evidence]; labels=np.array([b for _,b in evidence],dtype=bool)
    start=time.process_time()
    family=[]
    for p in patterns:
        raw=compile_regex(p); family.append((p,raw,bank.minimize(raw)))
    t,f=bank.table(family); encoded=bank.encode(words)
    m['shared_prepare_cpu_s']+=time.process_time()-start
    start=time.process_time()
    indexed=bank.indexed(t,f,encoded)[1][-1]
    m['indexed_cpu_s']+=time.process_time()-start
    start=time.process_time()
    qt,mp,err=bank.quotient(t)
    w=bank.weights(qt,np.float32)
    err+=bank.audit_weights(w,qt)
    rec=bank.recurrent(w,f,mp[encoded])
    m['recurrent_cpu_s']+=time.process_time()-start
    m['indexed_bytes']+=t.nbytes+f.nbytes
    m['recurrent_bytes']+=w.nbytes+mp.nbytes+f.nbytes
    start=time.process_time()
    truth=np.array([[bool(re.fullmatch(p,s)) for s in words] for p in patterns])
    m['independent_cpu_s']+=time.process_time()-start
    m['membership_checks']+=truth.size
    m['errors']+=int(err or rec[2] or not np.array_equal(indexed,truth) or not np.array_equal(rec[1][-1],truth))
    return dict(ident,survivors=[p for p,row in zip(patterns,rec[1][-1]) if np.all(row==labels)])


def put(db,s,r,w,b):
    assert db.record(s,r,w,b,sign(KEY,s,r,w,b))=='stored'


def run(path,reverse):
    m=Counter(); receipts=[]
    db=ReceiptLedger(path,KEY)
    for i in sorted(range(24),reverse=reverse):
        s=f'scope-{i}'; a,patterns=candidate_patterns(i)
        assert db.advance(s,0,1) and db.publish_bank(s,1,0,patterns)
        put(db,s,1,'',True);put(db,s,1,a,True)
        last=None
        for stage in range(4):
            r=2 if stage==3 else 1
            if stage==1:put(db,s,1,a*2,True)
            if stage==2:
                assert db.publish_bank(s,1,1,patterns[:-1])
                m['stale_bank_cas']+=not db.publish_bank(s,1,1,patterns)
            if stage==3:
                assert db.advance(s,1,2) and db.publish_bank(s,2,0,patterns[:-1])
                put(db,s,2,'',False)
            if last is not None:
                m['stale_holds']+=db.submit(s,r,last)=='held'
                m['stale_reads_held']+=db.current_receipt(s,r) is None
            receipt=compute(db.snapshot(s,r),m)
            if stage==1:
                m['naive_survivor_alias']+=receipt['survivors']==last['survivors']
            bads=[dict(receipt,bank='bad'),dict(receipt,evidence='bad'),dict(receipt,scope='other'),
                  dict(receipt,revision=r+1),dict(receipt,survivors=receipt['survivors']+['noncandidate']),
                  dict(receipt,survivors=receipt['survivors'][1:])]
            start=time.process_time()
            for bad in bads:
                assert bad!=receipt
                m['fabricated_holds']+=db.submit(s,r,bad)=='held'
            assert db.submit(s,r,receipt)=='stored'
            assert db.submit(s,r,receipt)=='replay'
            assert db.current_receipt(s,r)==receipt
            m['persistence_cpu_s']+=time.process_time()-start
            m['receipts']+=1
            receipts.append((i,stage,digest(receipt)))
            last=receipt
    db.close()
    for i in range(12):
        s=f'crash-{i}'; a,patterns=candidate_patterns(i)
        db=ReceiptLedger(path,KEY)
        assert db.advance(s,0,1) and db.publish_bank(s,1,0,patterns)
        put(db,s,1,'',True);receipt=compute(db.snapshot(s,1),m);db.close()
        for mode,code in (('before',77),('after',93)):
            pid=os.fork()
            if pid==0:
                child=ReceiptLedger(path,KEY)
                child.submit(s,1,receipt,crash=mode)
                os._exit(1)
            _,status=os.waitpid(pid,0)
            m['exits']+=1
            assert os.waitstatus_to_exitcode(status)==code
            db=ReceiptLedger(path,KEY)
            if mode=='before':
                m['recovered']+=db.current_receipt(s,1) is None
            else:
                m['recovered']+=db.current_receipt(s,1)==receipt and db.submit(s,1,receipt)=='replay'
            db.close()
    return dict(m),digest(sorted(receipts)),os.path.getsize(path)


def main(out):
    start=datetime.now(timezone.utc).isoformat();wall=time.perf_counter();cpu=time.process_time()
    children=resource.getrusage(resource.RUSAGE_CHILDREN)
    with tempfile.TemporaryDirectory() as temp:
        a,d,sa=run(Path(temp)/'a.db',False)
        b,e,sb=run(Path(temp)/'b.db',True)
    end=resource.getrusage(resource.RUSAGE_CHILDREN)
    child=end.ru_utime+end.ru_stime-children.ru_utime-children.ru_stime
    elapsed=time.perf_counter()-wall
    count_keys=[k for k in a if not k.endswith('_cpu_s')]
    gates=[a['receipts']==b['receipts']==96,
           a['errors']==b['errors']==0,
           all(x['stale_holds']==x['stale_reads_held']==72 and x['fabricated_holds']==576 and x['stale_bank_cas']==24 for x in (a,b)),
           all(x['exits']==x['recovered']==24 for x in (a,b)),
           d==e and all(a[k]==b[k] for k in count_keys), elapsed<=120]
    result=dict(started_at=start,completed_at=datetime.now(timezone.utc).isoformat(),
                forward=a,reverse=b,digest=d,reverse_digest=e,db_bytes=[sa,sb],
                gates=gates,economic=all(x['recurrent_cpu_s']<x['indexed_cpu_s'] for x in (a,b)),
                parent_cpu_s=time.process_time()-cpu,child_cpu_s=child,wall_s=elapsed)
    Path(out).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main(sys.argv[1])
