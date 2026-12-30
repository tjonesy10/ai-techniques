"""Bounded exact-row memo under interleaved document workloads."""
import collections
import datetime
import functools
import hashlib
import json
import os
import sys
import tempfile
import time
import zipfile
from decimal import Decimal
from pathlib import Path

from runtime import source_bound_dag as s, durable_dag as d, schema_reports as base
from runtime.persistent_worker import canon, hash_of
from tools.x540_document_dialogue import prepare, typed, reference
from tools.x539_source_bound_dag import independent, rehash
from tools.x536_conversation_dag import PIN, check
from tools.x538_turn_evidence import parents
from tools.x541_snapshot_cache import Backend, cpu

BUDGET=256*1024

class BoundedSnapshot:
    """Read both current rows in every transaction; cache exact validated rows only."""
    def __init__(self,capacity):
        self.capacity=capacity
        self.entries=collections.OrderedDict()
        self.size=self.peak=self.hits=self.misses=self.evictions=0

    def clear(self):
        self.entries.clear()
        self.size=0

    def __call__(self,c):
        rows=(
            c.execute("SELECT version,body,digest FROM dag_sources ORDER BY version DESC LIMIT 1").fetchone(),
            c.execute("SELECT version,body,bindings FROM dag_documents ORDER BY version DESC LIMIT 1").fetchone(),
        )
        if rows in self.entries:
            self.hits+=1
            self.entries.move_to_end(rows)
            return self.entries[rows][0]
        self.misses+=1
        src,document=rows
        if src is None or document is None or src[0]!=document[0]:
            return None
        try:
            cells=json.loads(src[1])
            if not d.cells_ok(cells) or hash_of([src[0],cells])!=src[2]:
                return None
            doc,bindings=json.loads(document[1]),json.loads(document[2])
            if type(bindings) is not dict:return None
            actual,values=s.materialize(src[0],doc,[b["address"] for b in bindings.values()])
            if canon(actual)!=canon(bindings) or canon(values)!=canon(cells):return None
        except (ValueError,TypeError,KeyError,OverflowError,AttributeError):
            return None
        value=(src[0],cells,src[2])
        # Serialized payload proxy, not Python resident memory.
        n=sum(len(str(v).encode("utf-8")) for row in rows for v in row)+len(canon(value).encode("utf-8"))
        if n<=BUDGET:
            while self.entries and (len(self.entries)>=self.capacity or self.size+n>BUDGET):
                _,(_,old)=self.entries.popitem(last=False)
                self.size-=old;self.evictions+=1
            self.entries[rows]=(value,n);self.size+=n;self.peak=max(self.peak,self.size)
        return value

class Interleaved(Backend):
    def __init__(self,capacity):
        super().__init__("single")
        if capacity:
            self.verifier=BoundedSnapshot(capacity)
            self.authorize=functools.partial(s._authorize,snapshot_fn=self.verifier)
            self.publish=functools.partial(s._publish,snapshot_fn=self.verifier,reuse=True)
            self.read=functools.partial(s._read,snapshot_fn=self.verifier,reuse=True)


def document_job(entry,root,reverse,backend,counts,traces):
    key,doc,new,edited,addresses,stages,holds=entry
    exit_publish=backend.child
    path=Path(root)/(hash_of(key)+".db");old={}
    epochs={i:base.set_grant(path,hash_of([key,i]),True) for i,_,_,_ in stages}
    for version,source in ((1,doc),(2,new)):
        digest,bindings,cells=backend.install(path,version,source,addresses)
        for i,why in holds:
            # An unresolved turn has no signed contract.
            assert backend.publish(path,hash_of([key,i]),{})=="held"
            counts["unqualified_turn_held"]+=1
        for j,(i,row,kind,p) in enumerate(reversed(stages) if reverse else stages):
            task=hash_of([key,i]);program=typed(p,bindings)
            ref=reference(source,p)
            if version==1:
                if kind=="observe":
                    assert tuple(p[0][1][1][:2]) in parents(row)
                    assert ref==[Decimal(row["annotation"]["cur_program"].strip())]
                else:assert ref==independent(row,p)
            values=d.evaluate(program,cells);assert check(values,ref)
            contract=dict(task=task,rev=version,epoch=epochs[i],version=version,source=digest,program=program,unit=d.ZERO)
            if version==2:
                prior=old[i]
                assert not backend.read(path,task,prior) and backend.publish(path,task,prior)=="held"
                counts["stale_held"]+=1
                affected=any(tuple(x[1])==edited for step in p for x in step[1:] if x[0]=="address")
                counts["affected" if affected else "unaffected"]+=1
                counts["result_changed" if values[-1]!=prior["values"][-1] else "result_unchanged"]+=1
                if not affected:assert values==prior["values"]
            assert backend.authorize(path,contract,d.sign(contract))=="accepted"
            r=d.make_receipt(contract,values)
            for invalid in (rehash(r,source="0"*64),rehash(r,task="wrong"),rehash(r,program=[])):
                assert backend.publish(path,task,invalid)=="held"
                counts["mutants"]+=1
            # Force exactly one exit per source revision and document.
            if j==0:
                code=exit_publish(path,task,r,"before" if version==1 else "after")
                assert code==(77 if version==1 else 93)
                if version==1:
                    assert not backend.read(path,task,r)
                counts["exits"]+=1
            assert backend.publish(path,task,r)==("reuse" if j==0 and version==2 else "publish")
            assert backend.read(path,task,r) and backend.publish(path,task,r)=="reuse"
            old[i]=r;counts[kind]+=1
            traces.append((key,i,version,r))
            yield None
        for i,why in holds:
            task=hash_of([key,i])
            assert backend.publish(path,task,rehash(r,task=task))=="held"
            counts["sibling_forgery_held"]+=1
    # One scoped revocation must not invalidate other current turn receipts.
    victim=stages[0][0];task=hash_of([key,victim]);base.set_grant(path,task,False)
    assert not backend.read(path,task,old[victim])
    for i,_,_,_ in stages[1:]:
        assert backend.read(path,hash_of([key,i]),old[i])
        counts["sibling_current"]+=1
    counts["revocations"]+=1


def corruption(bank,capacity):
    # Deliberate storage corruption outside the trusted importer. The
    # adversary does not possess or change the fixture issuer/runtime.
    b=Interleaved(capacity); held=0; restored=0
    with tempfile.TemporaryDirectory() as temp:
        for idx,(key,doc,_,_,addresses,stages,_) in enumerate(bank):
            path=Path(temp)/f"{idx}.db"
            task=hash_of(key);epoch=base.set_grant(path,task,True)
            digest,bindings,cells=b.install(path,1,doc,addresses)
            p=typed(stages[0][3],bindings)
            contract=dict(task=task,rev=1,epoch=epoch,version=1,source=digest,program=p,unit=d.ZERO)
            receipt=d.make_receipt(contract,d.evaluate(p,cells))
            assert b.authorize(path,contract,d.sign(contract))=="accepted"
            assert b.publish(path,task,receipt)=="publish" and b.read(path,task,receipt)
            altered_doc=json.loads(canon(doc))
            altered_doc["post_text"].append("tampered")
            altered_bindings=json.loads(canon(bindings))
            next(iter(altered_bindings.values()))["raw"]="0"*64
            altered_cells=json.loads(canon(cells))
            q=next(iter(altered_cells.values()));q[0]+=q[1]
            changed=(
                ("dag_documents","body",canon(altered_doc),canon(doc)),
                ("dag_documents","bindings",canon(altered_bindings),canon(bindings)),
                ("dag_sources","body",canon(altered_cells),canon(cells)),
            )
            for table,column,bad,good in changed:
                trigger="dag_documents_no_update" if table=="dag_documents" else "dag_sources_no_update"
                def mutate(value,source_digest):
                    with base.transaction(path) as c:
                        c.execute(f"DROP TRIGGER IF EXISTS {trigger}")
                        c.execute(f"UPDATE {table} SET {column}=? WHERE version=1",(value,))
                        if table=="dag_sources":
                            c.execute("UPDATE dag_sources SET digest=? WHERE version=1",(source_digest,))
                # Rehash exposed cell digest; it still cannot establish the
                # document/address relationship or match the old signed contract.
                mutate(bad,hash_of([1,altered_cells]))
                cold=Interleaved(capacity)
                for worker in (b,cold):
                    assert not worker.read(path,task,receipt)
                    assert worker.publish(path,task,receipt)=="held"
                    assert worker.authorize(path,contract,d.sign(contract))=="held"
                    held+=3
                mutate(good,digest)
                assert b.read(path,task,receipt)
                restored+=1
    return dict(held=held,restored=restored)


def timed(bank,capacity,burst,reverse):
    backend=Interleaved(capacity);counts=collections.Counter();traces=[]
    start=cpu();wall=time.perf_counter()
    resets=done=0
    with tempfile.TemporaryDirectory() as root:
        jobs=collections.deque(document_job(e,root,reverse,backend,counts,traces)
                               for e in (reversed(bank) if reverse else bank))
        while jobs:
            job=jobs.popleft()
            for _ in range(burst):
                try:next(job)
                except StopIteration:break
                done+=1
                if done in (48,96,144,192):
                    if capacity:backend.verifier.clear()
                    resets+=1
            else:jobs.append(job)
        db=sum(p.stat().st_size for p in Path(root).glob("*"))
    out=dict(counts=dict(counts),digest=hash_of(sorted(traces)),cpu_s=cpu()-start,
             wall_s=time.perf_counter()-wall,database_bytes=db,resets=resets)
    if capacity:
        v=backend.verifier
        out.update(hits=v.hits,misses=v.misses,evictions=v.evictions,peak_payload_bytes=v.peak)
    return out

def main(source,dest):
    start=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with open(source,"rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==PIN
    with zipfile.ZipFile(source) as z:turns=json.loads(z.read("data/dev_turn.json"))
    bank,screen=prepare(turns)
    results={}
    for burst in (1,4):
        results[str(burst)]={}
        for reverse in (False,True):
            results[str(burst)]["reverse" if reverse else "forward"]={
                str(n):timed(bank,n,burst,reverse) for n in ((24,4,1,0) if reverse else (0,1,4,24))}
    arms=[r for workload in results.values() for direction in workload.values() for r in direction.values()]
    controls={str(n):corruption(bank,n) for n in (0,1,4,24)}
    gates=[
        len(bank)==24 and len(turns)==1490,
        all(r["digest"]=="c16f104e96d4969f8140074de18a1da58bd28d49022f074d811f30283da88f2d" and r["counts"]==arms[0]["counts"] for r in arms),
        all(r["counts"]["exits"]==48 and r["counts"]["stale_held"]==98 and r["counts"]["sibling_current"]==74 for r in arms),
        all(c=={"held":432,"restored":72} for c in controls.values()),
        all(r["database_bytes"]==arms[0]["database_bytes"] and r["wall_s"]<180 and r["resets"]==4 for r in arms),
        all(r.get("peak_payload_bytes",0)<=BUDGET for r in arms),
    ]
    cost={str(n):all(direction[str(n)]["cpu_s"]<=.85*direction["0"]["cpu_s"] for workload in results.values() for direction in workload.values()) for n in (1,4,24)}
    result=dict(started_at=start,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                source_sha256=PIN,screen=screen,results=results,controls=controls,gates=gates,cost_gates=cost)
    Path(dest).write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,indent=2))

if __name__=="__main__":main(*sys.argv[1:])
