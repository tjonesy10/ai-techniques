"""Run exact recurrent pointer scanner and ordinary baseline on admitted rows."""
import collections,hashlib,json,resource,sys,time
from pathlib import Path
import numpy as np
from runtime import recurrent_pointer as rt
from tools.x569_admit import PINS

class ObjectPairs(list):pass
def reconstruct(node):
    if isinstance(node,ObjectPairs):
        d={}
        for k,v in node:
            if k in d:raise ValueError('duplicate')
            d[k]=reconstruct(v)
        return d
    if isinstance(node,list):return [reconstruct(x) for x in node]
    return node
def eligibility(row):
    if not isinstance(row,dict):return 'not-object'
    if row.get('disabled'):return 'disabled'
    if 'doc' not in row or not isinstance(row.get('patch'),list) or not ('expected' in row or 'error' in row):return 'missing-fields'
    if not row['patch']:return 'empty'
    for op in row['patch']:
        if not isinstance(op,dict) or op.get('op') not in ('test','replace','remove'):return 'unsupported-op'
        if not isinstance(op.get('path'),str) or (op['op'] in ('test','replace') and 'value' not in op):return 'invalid-fields'
        if op['op']=='remove' and op['path']=='':return 'root-remove'
    return 'eligible'
def load(root):
    src={};inventory=[];cases=[]
    for name,(identity,size) in sorted(PINS.items()):
        raw=(root/name).read_bytes();assert len(raw)==size and hashlib.sha1(f'blob {size}\0'.encode()+raw).hexdigest()==identity
        rows=json.loads(raw,object_pairs_hook=ObjectPairs);assert type(rows)==list
        src[name]=dict(sha256=hashlib.sha256(raw).hexdigest(),rows=len(rows))
        for i,obj in enumerate(rows):
            try:r=reconstruct(obj);reason=eligibility(r)
            except ValueError:reason='duplicate'
            inventory.append([name,i,reason])
            if reason=='eligible':cases.append((name,i,r))
    return src,inventory,cases
def main(root,out,reverse):
    start=time.perf_counter();cpu=time.process_time();src,inventory,cases=load(root)
    t=time.process_time();bank=rt.compile_bank(np.float64 if reverse else np.float32);build=time.process_time()-t
    transitions=[]
    for state in range(4):
        for c in range(5):
            v=np.eye(4,dtype=bank.dtype)[state];a=bank[c]@v
            assert a[:4].sum()==a[4:].sum()==1 and np.all((a==0)|(a==1))
            transitions.append([state,c,int(a[:4].argmax()),int(a[4:].argmax())])
    order=list(reversed(cases)) if reverse else cases
    t=time.process_time();direct={(f,i):rt.run(r['doc'],r['patch'],rt.decode_direct) for f,i,r in order};direct_cpu=time.process_time()-t
    t=time.process_time();recurrent={(f,i):rt.run(r['doc'],r['patch'],lambda p:rt.decode_recurrent(p,bank)) for f,i,r in order};rec_cpu=time.process_time()-t+build
    records=[]
    for f,i,r in order:
        a=direct[f,i];b=recurrent[f,i]
        assert a==b
        held=rt.run(r['doc'],r['patch'],lambda p:rt.decode_recurrent(p,bank),True)
        assert {k:v for k,v in held.items() if k!='controls'}=={k:v for k,v in a.items() if k!='controls'}
        records.append([f,i,held])
    canon=dict(source=src,inventory=inventory,transitions=transitions,records=sorted(records))
    out.write_text(json.dumps(dict(canonical=canon,digest=rt.digest(canon),direct_cpu=direct_cpu,recurrent_cpu=rec_cpu,build_cpu=build,bank_bytes=bank.nbytes,wall=time.perf_counter()-start,cpu=time.process_time()-cpu,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]=='reverse')
