"""Replay exact two-source comparisons; fixture approvals only."""
import copy
import hashlib
import json
import os
from pathlib import Path
import resource
import sys
import time
import tomllib

from runtime import cross_service_dependency as dep
from runtime import multi_source_comparison as rt
from tools.x554_cargo_reports import pins, read

KEY=b"public-x555-fixture"
MODES=("snapshot","refresh")


def grant_epoch(path,scope):
    with dep.transaction(path) as c:
        return c.execute("SELECT epoch FROM dep_grant WHERE scope=?",(scope,)).fetchone()[0]


def approve(path,task,role,mode,slot,rev,value,wrong_target=False):
    sub=rt.part(task,role); target=task+"/other" if wrong_target else task
    options=[[slot,rev,value]]
    offer=dep.offer(path,sub,1,target,mode,options)
    body=dict(task=sub,rev=1,mode=mode,source=slot,source_rev=rev,value=value,
              source_epoch=grant_epoch(path,"source:"+slot),
              target_epoch=grant_epoch(path,"target:"+sub),offer=offer,target=target)
    assert dep.approve(path,body,dep.sign(body,KEY),KEY)=="accepted"


def approvals(path,task,mode,rev,values,bad=None,partial=False):
    observation=None
    for index,(role,slot,value) in enumerate(zip(rt.ROLES,rt.SOURCES,values)):
        if bad=="source" and index==1: slot,value=rt.SOURCES[0],values[0]
        approve(path,task,role,mode,slot,rev,value,bad=="target" and index==1)
        if index==0 and partial:
            observation=[rt.publish(path,task,1,mode,KEY),rt.count(path,task,1)]
            assert observation==[None,0]
    return observation


def child(path,task,mode,phase):
    pid=os.fork()
    if not pid:
        try: rt.publish(path,task,1,mode,KEY,phase)
        finally: os._exit(1)
    return os.waitstatus_to_exitcode(os.waitpid(pid,0)[1])


def replay(source,out,order,recovery=False):
    path=out/"state.sqlite";p=pins();values=[];previous={};rows=[];details=[];controls=[]
    cpu=time.process_time();wall=time.perf_counter();initial=resource.getrusage(resource.RUSAGE_CHILDREN)
    direct_cpu=0.0; totals={k:0 for k in ("partial","mutants","bad_role","history","scope","exits","retries")}
    def check(kind,task,observed,expected,**context):
        controls.append(dict(kind=kind,task=task,observed=observed,**context))
        assert observed==expected
    for rev in range(1,7):
        vals=[];sets=[]
        # All twelve raw pins checked in runtime, no upstream code executed.
        for slot in rt.SOURCES:
            pin=p[slot][rev-1]
            raw_sha,graph=read(source,pin)
            ids=sorted(json.loads(k) for k in graph)
            sets.append(ids);vals.append((raw_sha,ids))
        start=time.process_time()
        direct=rt.compare(*sets)
        direct_cpu+=time.process_time()-start
        values=[None,None]
        for stage,idx in enumerate(order):
            slot=rt.SOURCES[idx]
            values[idx]=rt.install(path,slot,rev,*vals[idx])
            if previous:
                for mode,(task,r) in previous.items():
                    expected=[i==idx or stage==1 for i in range(2)] if mode=="snapshot" else None
                    check("history",task,rt.read(path,task,1,mode,r,KEY),expected,rev=rev,installed=slot,stage=stage)
                    totals["history"]+=1
        # Separate fresh tasks for each scope; restoring does not revive old
        # approvals. Main comparison gets current grants after diagnostics.
        for idx,role in enumerate(rt.ROLES):
            for scope_kind in ("source","target"):
                scope_tasks={}
                for mode in MODES:
                    task=f"scope-{rev}-{role}-{scope_kind}-{mode}"
                    approvals(path,task,mode,rev,values)
                    status,r,h=rt.publish(path,task,1,mode,KEY)
                    assert status=="published" and h==[False,False]
                    scope_tasks[mode]=(task,r)
                # Source scope shared between modes; target scope role-specific.
                if scope_kind=="source":
                    scope="source:"+rt.SOURCES[idx]
                    dep.grant(path,scope,False)
                    for mode,(task,r) in scope_tasks.items():
                        check("scope",task,rt.read(path,task,1,mode,r,KEY),None,phase="revoked")
                        totals["scope"]+=1
                    dep.grant(path,scope,True)
                    for mode,(task,r) in scope_tasks.items():
                        check("scope",task,rt.read(path,task,1,mode,r,KEY),None,phase="restored")
                        totals["scope"]+=1
                else:
                    for mode,(task,r) in scope_tasks.items():
                        scope="target:"+rt.part(task,role)
                        dep.grant(path,scope,False)
                        check("scope",task,rt.read(path,task,1,mode,r,KEY),None,phase="revoked")
                        dep.grant(path,scope,True)
                        check("scope",task,rt.read(path,task,1,mode,r,KEY),None,phase="restored")
                        totals["scope"]+=2
        for bad in ("source","target"):
            task=f"invalid-{rev}-{bad}"
            approvals(path,task,"refresh",rev,values,bad)
            check("bad_role",task,[rt.publish(path,task,1,"refresh",KEY),rt.count(path,task,1)],[None,0])
            totals["bad_role"]+=1
        previous={}
        for mode in MODES:
            task=f"pair-{rev}-{mode}"
            check("partial",task,approvals(path,task,mode,rev,values,partial=True),[None,0])
            totals["partial"]+=1
            if recovery:
                check("exit",task,[child(path,task,mode,"before"),rt.count(path,task,1)],[77,0],phase="before")
                check("exit",task,[child(path,task,mode,"after"),rt.count(path,task,1)],[93,1],phase="after")
                totals["exits"]+=2
            status,r,h=rt.publish(path,task,1,mode,KEY)
            assert status==("reuse" if recovery else "published") and h==[False,False]
            assert r["results"]==direct
            retry=rt.publish(path,task,1,mode,KEY)
            assert retry==("reuse",r,h)
            check("retry",task,[retry[0],retry[1]["digest"],rt.count(path,task,1),rt.read(path,task,1,mode,r,KEY)],["reuse",r["digest"],1,h])
            totals["retries"]+=1
            for field in ("left","right","operation","count","digest","extra"):
                m=copy.deepcopy(r)
                if field=="count":m["results"]["shared"]["count"]+=1
                elif field=="digest":m["results"]["shared"]["digest"]="0"*64
                else:m[field]="not-the-approved-value"
                check("mutant",task,rt.read(path,task,1,mode,m,KEY),None,field=field)
                totals["mutants"]+=1
            rows.append(dict(rev=rev,mode=mode,receipt=r))
            previous[mode]=(task,r)
        details.append(dict(rev=rev,manifests=[v[0] for v in vals],packages=list(map(len,sets)),
                            results=direct))
    trace="".join(rt.canon(r)+"\n" for r in rows)
    (out/"canonical.jsonl").write_text(trace)
    (out/"controls.jsonl").write_text("".join(rt.canon(v)+"\n" for v in controls))
    end=resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(totals=totals,details=details,sha256=hashlib.sha256(trace.encode()).hexdigest(),
                parent_cpu_s=time.process_time()-cpu,
                child_cpu_s=end.ru_utime+end.ru_stime-initial.ru_utime-initial.ru_stime,
                wall_s=time.perf_counter()-wall,direct_set_cpu_s=direct_cpu,sqlite_bytes=path.stat().st_size)


def main():
    source,out=map(Path,sys.argv[1:]);out.mkdir(exist_ok=True)
    results={}
    for name,order,recovery in (("forward",(0,1),False),("reverse",(1,0),False),("recovery",(0,1),True)):
        dest=out/name;dest.mkdir(exist_ok=False)
        results[name]=replay(source,dest,order,recovery)
    assert len({r["sha256"] for r in results.values()})==1
    print(json.dumps(results,sort_keys=True,indent=2))

if __name__=="__main__": main()
