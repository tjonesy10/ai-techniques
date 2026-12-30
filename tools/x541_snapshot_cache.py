"""Matched source snapshot validation cost on X540's frozen dialogue bank."""
import datetime
import functools
import hashlib
import json
import os
import resource
import sys
import tempfile
import time
import zipfile
from pathlib import Path

from runtime import source_bound_dag as s, durable_dag as d, schema_reports as base
from runtime.persistent_worker import canon,hash_of
from tools.x540_document_dialogue import prepare,run,typed
from tools.x536_conversation_dag import PIN


class Backend:
    def __init__(self,mode):
        self.verifier=s.ValidatedSnapshot() if mode=="memo" else s.snapshot
        reuse=mode!="double"
        self.install=s.install
        self.authorize=functools.partial(s._authorize,snapshot_fn=self.verifier)
        self.publish=functools.partial(s._publish,snapshot_fn=self.verifier,reuse=reuse)
        self.read=functools.partial(s._read,snapshot_fn=self.verifier,reuse=reuse)

    def child(self,path,task,receipt,mode):
        pid=os.fork()
        if pid==0:
            self.publish(path,task,receipt,mode)
            os._exit(99)
        _,status=os.waitpid(pid,0)
        return os.waitstatus_to_exitcode(status)


def cpu():
    c=resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time()+c.ru_utime+c.ru_stime


def timed(bank,mode,reverse):
    b=Backend(mode); sizes=[]
    def finalize(path):
        sizes.append(sum(p.stat().st_size for p in path.parent.glob(path.name+"*")))
    start=cpu()
    r=run(bank,reverse,b,b.child,finalize)
    r.update(cpu_s=cpu()-start,database_bytes=sum(sizes))
    if mode=="memo":
        r.update(parent_hits=b.verifier.hits,parent_misses=b.verifier.misses)
    return r


def corruption(bank,mode):
    # Deliberate storage corruption outside the trusted importer. The
    # adversary does not possess or change the fixture issuer/runtime.
    b=Backend(mode); held=0; restored=0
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
                cold=Backend(mode)
                for worker in (b,cold):
                    assert not worker.read(path,task,receipt)
                    assert worker.publish(path,task,receipt)=="held"
                    assert worker.authorize(path,contract,d.sign(contract))=="held"
                    held+=3
                mutate(good,digest)
                assert b.read(path,task,receipt)
                restored+=1
    return dict(held=held,restored=restored)


def main(source,dest):
    start=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with open(source,"rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==PIN
    with zipfile.ZipFile(source) as z:turns=json.loads(z.read("data/dev_turn.json"))
    bank,screen=prepare(turns)
    forward={m:timed(bank,m,False) for m in ("double","single","memo")}
    reverse={m:timed(bank,m,True) for m in ("memo","single","double")}
    controls={m:corruption(bank,m) for m in ("double","single","memo")}
    arms=[*forward.values(),*reverse.values()]
    gates=[
        len(bank)==24 and len(turns)==1490,
        all(x["counts"]==arms[0]["counts"] and x["digest"]=="c16f104e96d4969f8140074de18a1da58bd28d49022f074d811f30283da88f2d" for x in arms),
        all(x["counts"]["exits"]==48 and x["counts"]["stale_held"]==98 and x["counts"]["sibling_current"]==74 for x in arms),
        all(c=={"held":432,"restored":72} for c in controls.values()),
        all(x["database_bytes"]==arms[0]["database_bytes"] and x["wall_s"]<180 for x in arms),
        all(v["memo"]["parent_hits"]>v["memo"]["parent_misses"]>=48 for v in (forward,reverse)),
    ]
    cost=all(v["memo"]["cpu_s"]<=0.85*v["single"]["cpu_s"] for v in (forward,reverse))
    result=dict(started_at=start,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                source_sha256=PIN,screen=screen,forward=forward,reverse=reverse,controls=controls,
                gates=gates,cost_gate=cost)
    Path(dest).write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,indent=2))

if __name__=="__main__":main(*sys.argv[1:])
