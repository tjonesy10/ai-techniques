"""Exact dependency scheduling over pinned MultiWOZ prior-state timelines."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import time

from runtime import cross_service_dependency as d
from runtime.persistent_worker import hash_of

KEY=b"public-X553-fixture-key-not-authority"
PINS={"dev/dialogues_001.json":"e7ddb563e4da5766ea820cc826dead77e7ca219c19b761e218d62d9c999a252e",
      "test/dialogues_001.json":"d6f43876cf130fdb2dfa8f96bc056b0995354137f02122e004925d01264ed386",
      "test/dialogues_002.json":"89af95d8f596a448e733d59b31be78f1dd1632eddd99d5cb298a3fcb1ac9d185"}
NEW="dev/dialogues_002.json"
BLOB="90e368c50db6bb8d6fbec2fa396e71396ca5a3f7"
TARGETS={"taxi-departure","taxi-destination","taxi-arriveby","taxi-leaveat"}


def key(x):
    return hash_of([t["utterance"] for t in x["turns"]])


def load(root):
    old_ids=set(); old_keys=set(); pins={}
    for name in [*PINS,NEW]:
        b=(root/name).read_bytes()
        sha=hashlib.sha256(b).hexdigest()
        blob=hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
        if name==NEW:
            assert blob==BLOB and len(b)==10708830
            new=json.loads(b)
        else:
            assert PINS[name]==sha
            for row in json.loads(b):
                old_ids.add(row["dialogue_id"]); old_keys.add(key(row))
        pins[name]=dict(bytes=len(b),sha256=sha,git_blob=blob)
    ids=Counter(row["dialogue_id"] for row in new)
    keys=Counter(key(row) for row in new)
    accepted=[]; excluded=[]
    for row in new:
        reasons=[]
        if row["dialogue_id"] in old_ids or key(row) in old_keys: reasons.append("prior")
        if ids[row["dialogue_id"]]>1 or keys[key(row)]>1: reasons.append("duplicate")
        if reasons: excluded.append([row["dialogue_id"],key(row),reasons])
        else: accepted.append(row)
    return accepted,dict(pins=pins,total=len(new),excluded=excluded,admitted=len(accepted))


def updates(t, prior):
    # Only present service frames replace their service state. Empty values
    # and disappearing slots are explicit revisions, not inherited strings.
    nxt=dict(prior)
    for f in t["frames"]:
        if "state" not in f: continue
        service=f["service"]
        for slot in list(nxt):
            if slot.startswith(service+"-"): del nxt[slot]
        for slot,values in f["state"]["slot_values"].items():
            vals=tuple(sorted(set(values)))
            if vals: nxt[slot]=vals
    return nxt


def value_hash(v):
    return hash_of(v[0]) if len(v)==1 else hash_of(list(v))


def dialogue(path,row,indexed,counts):
    ident=row["dialogue_id"]; prior={}; revs={}; tasks={}; by_source=defaultdict(set)
    cache={}; traces=[]; recovered=False; annotations=[]
    def source_name(s): return ident+":"+s
    def event(name,affected,changed=(),new=()):
        nonlocal recovered
        with d.transaction(path) as c:
            candidates=sorted(affected if indexed else tasks)
            for task in candidates:
                pair=d.eligible(c,task,KEY)
                cache[task]="held" if pair is None else ("historical" if pair[1] else "current")
                counts["checks"]+=1
            # Rendering all statuses is part of the budget, not a hidden
            # difference between selective and full scans.
            traces.append(dict(event=name,changed=list(changed),new=list(new),
                               state=sorted(cache.items())))
    for t in row["turns"]:
        if t["speaker"]!="USER": continue
        turn=int(t["turn_id"]); new=[]
        for fi,f in enumerate(t["frames"]):
            for ai,a in enumerate(f.get("slots",[])):
                target=a.get("slot")
                if target not in TARGETS: continue
                s=a.get("copy_from"); pv=prior.get(s,())
                label=a.get("value",[])
                actual=f["state"]["slot_values"].get(target,[])
                why="literal" if s is None else "unsupported"
                if s is not None and len(pv)==1 and pv[0] in label and pv[0] in actual:
                    why="confirmed"
                    for mode in ("snapshot","refresh"):
                        task=f"{ident}:{turn}:{fi}:{ai}:{mode}"
                        v=value_hash(pv); sn=source_name(s); sr=revs[s]
                        offer=d.offer(path,task,1,target,mode,[[sn,sr,v]])
                        b=dict(task=task,rev=1,target=target,mode=mode,source=sn,source_rev=sr,value=v,
                               source_epoch=1,target_epoch=1,offer=offer)
                        assert d.approve(path,b,d.sign(b,KEY),KEY)=="accepted"
                        tasks[task]=(s,sr,v,mode,target)
                        if indexed: by_source[s].add(task)
                        new.append(task)
                    counts["confirmed"]+=1
                counts[why]+=1 if why!="confirmed" else 0
                annotations.append([turn,fi,ai,target,s,why])
        nxt=updates(t,prior); changed=[]
        for s in sorted(set(prior)|set(nxt)):
            old=prior.get(s,()); cur=nxt.get(s,())
            if old==cur: continue
            revs[s]=revs.get(s,0)+1
            digest=value_hash(cur)
            d.install(path,source_name(s),revs[s],digest)
            changed.append([s,revs[s],digest])
            counts["source_revisions"]+=1
            if any(info[0]==s for info in tasks.values()): counts["dependent_changes"]+=1
        prior=nxt
        affected=set(new)
        if indexed:
            for s,_,_ in changed: affected.update(by_source[s])
        event(turn,affected,changed,new)
        if tasks and not recovered:
            # Rebuild from durable approval records (no cached status survives).
            cache.clear(); by_source.clear(); tasks.clear()
            with d.transaction(path) as c:
                rows=c.execute("SELECT a.body FROM dep_approval a JOIN dep_offer o ON a.task=o.task AND a.rev=o.rev WHERE substr(a.task,1,?)=?", (len(ident)+1,ident+":")).fetchall()
                for (raw,) in rows:
                    b=json.loads(raw); s=b["source"].removeprefix(ident+":")
                    tasks[b["task"]]=(s,b["source_rev"],b["value"],b["mode"],b["target"])
                    if indexed: by_source[s].add(b["task"])
            event("rebuild",set(tasks))
            counts["recoveries"]+=1; recovered=True
    if tasks:
        ordered=sorted(tasks,key=lambda q:(*[int(x) for x in q.split(":")[-4:-1]],q.split(":")[-1]!="snapshot"))
        first=ordered[0]; source=tasks[first][0]
        other=next((q for q in ordered if tasks[q][0]!=source),None)
        target=other or first
        def revoke(scope,affected,prefix):
            for grant in (False,True):
                d.grant(path,scope,grant)
                event(prefix+":"+("restore" if grant else "revoke"),affected)
        if other is None: revoke("target:"+target,{target},"target")
        revoke("source:"+source_name(source),by_source[source] if indexed else set(tasks),"source")
        if other is not None: revoke("target:"+target,{target},"target")
        fanout=Counter(v[0] for v in tasks.values())
        counts["natural_shared_sources"]+=sum(n>2 for n in fanout.values())
        counts["natural_max_copy_fanout"]=max(counts["natural_max_copy_fanout"],max(fanout.values())//2)
    return dict(dialogue=ident,annotations=annotations,obligations=sorted([k,*v] for k,v in tasks.items()),events=traces)


def run(root,out):
    out.mkdir(parents=True,exist_ok=True)
    results={}
    for reverse in (False,True):
        for indexed in (False,True):
            arm=("index" if indexed else "full")+("-reverse" if reverse else "-forward")
            path=out/(arm+".sqlite"); path.unlink(missing_ok=True)
            cpu=time.process_time(); wall=time.perf_counter()
            rows,source=load(root)
            counts=Counter()
            receipts=[dialogue(path,row,indexed,counts) for row in (reversed(rows) if reverse else rows)]
            receipts.sort(key=lambda x:x["dialogue"])
            dest=out/(arm+".jsonl")
            dest.write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in receipts))
            results[arm]=dict(cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-wall,
                              sqlite_bytes=path.stat().st_size,counts=dict(counts),
                              trace_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),source=source)
            path.unlink()
            print(arm,results[arm]["cpu_s"],dict(counts),flush=True)
    (out/"result.json").write_text(json.dumps(results,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
