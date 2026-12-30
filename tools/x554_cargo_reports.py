"""Bounded local Cargo.lock graph read-only revision experiment."""
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import sys
import time
import tomllib
from collections import defaultdict

from runtime import revisioned_dependency_reports as rt

PROTOCOL=Path(__file__).resolve().parents[1]/"docs/cargo-dependency-revalidation-protocol.md"
DEP=re.compile(r"([^\s()]+)(?: ([^\s()]+))?(?: \((.+)\))?\Z")


def pins():
    out=defaultdict(list)
    for line in PROTOCOL.read_text().splitlines():
        if line.startswith(("| BurntSushi/","| astral-sh/")):
            repo,tag,commit,blob,size=map(str.strip,line.split("|")[1:-1])
            out[repo].append(dict(repo=repo,tag=tag,commit=commit,blob=blob,bytes=int(size)))
    assert len(out)==2 and all(len(v)==6 for v in out.values())
    return dict(out)


def graph(raw):
    obj=tomllib.loads(raw.decode())
    rows=obj["package"]
    key=lambda p: (p["name"],p["version"],p.get("source",""))
    keys=[key(p) for p in rows]
    if len(set(keys))!=len(keys): raise ValueError("duplicate package")
    index=defaultdict(list)
    for k in keys:index[k[0]].append(k)
    out={}
    for p,k in zip(rows,keys):
        deps=[]
        for s in p.get("dependencies",[]):
            m=DEP.fullmatch(s)
            if m is None: raise ValueError("dependency syntax "+s)
            name,version,source=m.groups()
            found=[q for q in index[name] if (version is None or version==q[1]) and (source is None or source==q[2])]
            if len(found)!=1:raise ValueError("ambiguous or missing "+s)
            deps.append(rt.canon(found[0]))
        deps.sort()
        if len(set(deps))!=len(deps):raise ValueError("duplicate edge")
        out[rt.canon(k)]=[rt.digest([p,deps]),deps]
    return out


def read(root,p):
    b=(root/p["repo"]/p["tag"]/"Cargo.lock").read_bytes()
    assert len(b)==p["bytes"]
    assert hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==p["blob"]
    return hashlib.sha256(b).hexdigest(),graph(b)


def child(path,repo,rev,manifest,g,arm,phase):
    pid=os.fork()
    if pid==0:
        try: rt.install(path,repo,rev,manifest,g,arm,phase)
        finally: os._exit(1)
    _,status=os.waitpid(pid,0)
    return os.waitstatus_to_exitcode(status)


def series(root,path,repo,series,arm,recovery=False):
    begin=time.perf_counter();cpu=time.process_time();child_before=resource.getrusage(resource.RUSAGE_CHILDREN)
    rows=[]; stats=[]; old={}
    for rev,p in enumerate(series,1):
        rev_time=time.process_time()
        manifest,g=read(root,p)
        exits=[]
        if recovery and rev==3:
            initial=rt.cardinality(path,repo)
            exits.append(child(path,repo,rev,manifest,g,arm,"before"))
            assert exits[-1]==77 and rt.cardinality(path,repo)==initial
            assert rt.snapshot(path,repo)==old
            exits.append(child(path,repo,rev,manifest,g,arm,"after"))
            assert exits[-1]==93 and rt.cardinality(path,repo)==[initial[0]+1,initial[1]+len(g)]
        result=rt.install(path,repo,rev,manifest,g,arm)
        assert result["status"]==("reuse" if exits else "installed")
        current=rt.snapshot(path,repo)
        assert len(current)==len(g)
        assert all(rt.accept(current,r) for r in current.values())
        stale=sum(not rt.accept(current,r) for r in old.values())
        assert stale==len(old)
        mutations=0
        for r in current.values():
            for change in (dict(root=r["root"]+"!"),dict(body="0"*64),dict(manifest="0"*64),dict(count=r["count"]+1)):
                assert not rt.accept(current,dict(r,**change));mutations+=1
        pre=rt.cardinality(path,repo)
        assert rt.install(path,repo,rev,manifest,g,arm)["status"]=="reuse"
        try: rt.install(path,repo,rev,"0"*64,g,arm)
        except ValueError: pass
        else: raise AssertionError("wrong same-revision source accepted")
        assert rt.cardinality(path,repo)==pre
        rows.extend(current.values())
        stats.append(dict(tag=p["tag"],rev=rev,manifest=manifest,roots=len(g),edges=sum(len(x[1]) for x in g.values()),**result,
                          stale_held=stale,mutants_held=mutations,exits=exits,cardinality=pre,cpu_s=time.process_time()-rev_time))
        old=current
    child_after=resource.getrusage(resource.RUSAGE_CHILDREN)
    child_cpu=child_after.ru_utime+child_after.ru_stime-child_before.ru_utime-child_before.ru_stime
    return rows,dict(cpu_s=time.process_time()-cpu+child_cpu,child_cpu_s=child_cpu,wall_s=time.perf_counter()-begin,revisions=stats)


def run(root,out):
    out.mkdir(parents=True,exist_ok=True)
    pin=pins(); results={}
    for direction,recovery in (("forward",False),("reverse",False),("recovery",True)):
        repos=list(pin) if direction!="reverse" else list(reversed(pin))
        for arm in ("dfs","bitset","affected"):
            name=direction+"-"+arm; path=out/(name+".sqlite");path.unlink(missing_ok=True)
            allrows=[];metrics={}
            for repo in repos:
                rows,m=series(root,path,repo,pin[repo],arm,recovery)
                # Attribute rendering cost to the corresponding repository.
                start=time.process_time();wall=time.perf_counter()
                encoded=[json.dumps(x,sort_keys=True)+"\n" for x in rows]
                m["cpu_s"]+=time.process_time()-start;m["wall_s"]+=time.perf_counter()-wall
                allrows.extend(encoded);metrics[repo]=m
            dest=out/(name+".jsonl")
            # Sorting and final file write are common; report explicitly.
            start=time.process_time();wall=time.perf_counter()
            dest.write_text("".join(sorted(allrows)))
            rendering=dict(cpu_s=time.process_time()-start,wall_s=time.perf_counter()-wall)
            results[name]=dict(repositories=metrics,final_render=rendering,sqlite_bytes=path.stat().st_size,sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
            print(name,{k:round(v["cpu_s"],4) for k,v in metrics.items()},flush=True)
            path.unlink()
    (out/"result.json").write_text(json.dumps(results,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
