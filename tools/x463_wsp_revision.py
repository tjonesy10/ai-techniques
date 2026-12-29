import gzip,hashlib,json,random,resource,sys,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
from runtime.wsp_hidden import Machine,words,distinguishing_word
from runtime.wsp_conformance import expansion
from runtime.wsp_revision import Receipt,Certificate,trusted,admissible
from runtime.wsp_sequence import Program,compile_program,rollout
from tools.x461_wsp_reuse import detector,obj
MODES=('stale','blind','cold','guarded')
PATTERNS=('0001','0010','0100','0111','1000','1011','1101','1110')
def cohort(machines,pred):
    qs=words(6);banned=set()
    for rows in (json.loads(Path('runs/X459-dev-001/fixtures.json').read_text())['fixtures'],*[json.loads(gzip.decompress(Path(f'runs/X{k}-dev-001/receipts.json.gz').read_bytes())) for k in (460,461,462)]):
        for row in rows:
            a=row['teacher'];m=Machine(tuple(map(tuple,a['table'])),tuple(a['outputs']))
            banned.add(tuple(m.trace(w)[-1] for w in qs))
    rng=random.Random(4632026)
    return [machines[j] for j in rng.sample([i for i,m in enumerate(machines) if len(m.table)==4 and tuple(pred[i]) not in banned],56)]
def successor(m,i):
    if i<18:
        j=random.Random(4636000+i).randrange(4)
        return Machine(m.table,tuple(v^(j==k) for k,v in enumerate(m.outputs)))
    if i<36:
        choices=[(p,s,v) for p in range(4) for s in range(2) for v in range(4) if m.table[p][s]!=v];random.Random(4636000+i).shuffle(choices)
        for p,s,v in choices:
            a=[list(r) for r in m.table];a[p][s]=v;n=Machine(tuple(map(tuple,a)),m.outputs)
            if distinguishing_word(m,n) is not None:return n
        raise AssertionError('no mutation')
    if i<48:return m
    return detector(PATTERNS[i-48])
def discover(pred,receipts,carry):
    ids=np.arange(len(pred));used=set();trail=[]
    for r in carry:
        used.add(r.scope);ids=ids[pred[ids,r.scope]==r.value]
    while len(ids)>1:
        n=pred[ids].sum(axis=0).astype(int);split=np.minimum(n,len(ids)-n)
        for q in used:split[q]=0
        q=int(split.argmax())
        if split[q]==0:break
        r=receipts[q];ids=ids[pred[ids,q]==r.value];used.add(q);trail.append(r)
    return ids,trail
def compiled(m):
    table=m.table if len(m.table)>1 else (m.table[0],)*2;out=m.outputs if len(m.outputs)>1 else m.outputs*2
    w=compile_program(Program(table,0,24),np.float32)
    h=hashlib.sha256((w.digest()+json.dumps(out)).encode()).hexdigest()
    return w,out,h
def run(d):
    d.mkdir(parents=True,exist_ok=True);start=time.process_time();wall=time.perf_counter()
    machines,pred,packed,_=expansion();qs=words(6);bank_cpu=time.process_time()-start
    cases=cohort(machines,pred);rows=[];groups={};stale_block=altered_block=source_block=bound_block=compiled_count=0;compile_cpu=0.;initial_cpu=0.
    for i,old in enumerate(cases):
        group='output' if i<18 else 'transition' if i<36 else 'nochange' if i<48 else 'revoked';bound=i<48;new=successor(old,i);rng=random.Random(4639000+i)
        panel=[tuple(rng.randrange(2) for _ in range(n)) for n in (8,12,16,24) for _ in range(2)]
        prior=[Receipt(q,1,old.trace(w)[-1]) for q,w in enumerate(qs)]
        current=[Receipt(q,2 if q%7==0 or r.value!=new.trace(qs[q])[-1] else 1,new.trace(qs[q])[-1]) for q,r in enumerate(prior)]
        manifest={r.scope:(r.revision,r.digest()) for r in current}
        begin=time.process_time();ids,first=discover(pred,prior,[]);initial_cpu+=time.process_time()-begin
        assert len(ids)==1 and distinguishing_word(machines[int(ids[0])],old) is None
        base=machines[int(ids[0])];b=time.process_time();_,_,old_hash=compiled(base);compile_cpu+=time.process_time()-b
        old_cert=Certificate(1,old_hash)
        assert not admissible(old_cert,2,old_hash,bound,True);stale_block+=1
        retained=[r for r in first if trusted(r,manifest)]
        for r in first:
            if r not in retained:
                assert not trusted(r,manifest);source_block+=1
            forged=Receipt(r.scope,current[r.scope].revision,1-current[r.scope].value)
            assert not trusted(forged,manifest);source_block+=1
        row=dict(index=i,group=group,old=obj(old),new=obj(new),bound=bound,old_artifact=old_hash,prior=[asdict(r) for r in prior],current=[asdict(r) for r in current],manifest=manifest,first=[asdict(r) for r in first],panel=panel,arms={})
        for mode in MODES:
            b=time.process_time()
            if mode=='stale':candidate=base;trail=[];carry=[];left=1
            else:
                carry=first if mode=='blind' else retained if mode=='guarded' else []
                ids,trail=discover(pred,current,carry);left=len(ids);candidate=machines[int(ids[0])] if left==1 else None
            cpu=time.process_time()-b;witness=distinguishing_word(candidate,new) if candidate else None
            artifact=None;released=False;bits=[]
            if mode=='guarded':
                if candidate:
                    b=time.process_time();w,out,artifact=compiled(candidate);cert=Certificate(2,artifact)
                    released=admissible(cert,2,artifact,bound,left==1)
                    assert not admissible(cert,2,'0'*64,bound,True);altered_block+=1
                    if released:
                        for word in panel:
                            tr,_=rollout(w,0,word,len(word));st=tr[:,:len(out)]
                            assert np.all((st==0)|(st==1)) and np.all(st.sum(axis=1)==1)
                            bits.append([out[j] for j in st.argmax(axis=1)])
                        compiled_count+=len(bits)
                    compile_cpu+=time.process_time()-b
                if not bound:
                    assert not released
                    # Even a syntactically valid current certificate cannot authorize a revoked bound.
                    assert not admissible(Certificate(2,old_hash),2,old_hash,False,True);bound_block+=1
            row['arms'][mode]=dict(candidate=obj(candidate) if candidate else None,witness=witness,carry=[asdict(x) for x in carry],trail=[asdict(x) for x in trail],left=left,artifact=artifact,released=released,bits=bits)
            s=groups.setdefault(group,{}).setdefault(mode,dict(correct=0,false=0,hold=0,reads=0,symbols=0,retained=0,released=0,cpu_s=0.))
            s['correct']+=candidate is not None and witness is None;s['false']+=witness is not None;s['hold']+=candidate is None;s['reads']+=len(trail);s['symbols']+=sum(len(qs[r.scope]) for r in trail);s['retained']+=len(carry);s['released']+=released;s['cpu_s']+=cpu
        rows.append(row)
    raw=(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n').encode();(d/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    score=dict(groups=groups,cases=len(rows),bank_sha256=hashlib.sha256(packed.tobytes()).hexdigest(),receipt_sha256=hashlib.sha256(raw).hexdigest(),stale_block=stale_block,altered_block=altered_block,source_block=source_block,bound_block=bound_block,compiled_count=compiled_count,bank_cpu_s=bank_cpu,initial_cpu_s=initial_cpu,compile_cpu_s=compile_cpu,cpu_s=time.process_time()-start,wall_s=time.perf_counter()-wall,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (d/'score.json').write_text(json.dumps(score,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]))
