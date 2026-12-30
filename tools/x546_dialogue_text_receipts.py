"""New QuAC train cohort: exact text evidence contracts, not QA accuracy."""
import collections
import datetime
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path

from runtime import source_text_receipts as s, schema_reports as base
from runtime.persistent_worker import hash_of

PIN="ff5cca5a2e4b4d1cb5b5ced68b9fce88394ef6d93117426d6d4baafbcc05c56a"
KEY=b"X546-public-fixture-issuer-not-a-real-credential"
SENTINEL=" CANNOTANSWER"


def prepare(data):
    counts=collections.Counter()
    selected=[]
    titles=set()
    for page in sorted(data,key=lambda p:hash_of([p["title"],p["paragraphs"][0]["id"]])):
        for p in page["paragraphs"]:
            counts["documents"]+=1
            context=p["context"]
            positive=[];negative=[]
            for i,q in enumerate(p["qas"]):
                counts["questions"]+=1
                if not context.endswith(SENTINEL):
                    counts["unsupported_context"]+=1;continue
                answers=q["answers"]+[q["orig_answer"]]
                if not all(type(a["answer_start"]) is int and a["answer_start"]>=0
                           and a["text"] and context[a["answer_start"]:a["answer_start"]+len(a["text"])]==a["text"]
                           for a in answers):
                    counts["invalid_annotation"]+=1;continue
                flags={a["text"]=="CANNOTANSWER" for a in answers}
                if flags=={True}:
                    counts["no_answer"]+=1
                    if i>0:negative.append(q["id"])
                    continue
                coords={(a["answer_start"],a["answer_start"]+len(a["text"]),a["text"]) for a in answers}
                if flags!={False} or len(coords)!=1:
                    counts["ambiguous"]+=1;continue
                a,b,t=next(iter(coords))
                if b>len(context)-len(SENTINEL) or b-a>s.MAX_SPAN:
                    counts["unsupported_span"]+=1;continue
                counts["positive"]+=1
                if i>0:positive.append((q["id"],a,b,t))
            title=page["title"].strip().casefold()
            if (len(selected)<24 and title not in titles and len(positive)>=2 and negative
                    and 1<=len(context)-len(SENTINEL)<=s.MAX_SOURCE-20000):
                selected.append((p["id"],context[:-len(SENTINEL)],positive[:4],negative[:2]))
                titles.add(title)
    return selected,dict(counts)


def mutated(r,**kw):
    out=dict(r,**kw)
    out.pop("digest")
    return dict(out,digest=hash_of(out))


def child(path,task,r,mode):
    pid=os.fork()
    if pid==0:
        s.publish(path,task,r,KEY,mode)
        os._exit(99)
    _,status=os.waitpid(pid,0)
    return os.waitstatus_to_exitcode(status)


def replay(selected,reverse=False):
    start=time.process_time();wall=time.perf_counter()
    counts=collections.Counter();traces=[]
    with tempfile.TemporaryDirectory() as root:
        for pid,context,pos,neg in reversed(selected) if reverse else selected:
            path=Path(root)/(hash_of(pid)+".db")
            positive=[(hash_of([pid,q]),a,b,t) for q,a,b,t in pos]
            negative=[hash_of([pid,q]) for q in neg]
            tasks={task:base.set_grant(path,task,True) for task,*_ in positive}
            for task in negative:base.set_grant(path,task,True)
            first=min(tasks);old={}
            # Freeze synthetic shift and equal-text decoys independent of replay order.
            prefix="Revision notes:\n";decoys={}
            for task,_,_,t in positive:
                decoys[task]=len(prefix),len(prefix)+len(t)
                prefix+=t+"\n"
            for version in (1,2):
                text=context if version==1 else prefix+context
                digest=s.install(path,version,text)
                shift=0 if version==1 else len(prefix)
                for task,a,b,t in reversed(positive) if reverse else positive:
                    # Exact source offset from released annotation plus explicit authored rebase.
                    lo,hi=a+shift,b+shift
                    assert text[lo:hi]==t
                    contract=dict(task=task,rev=version,epoch=tasks[task],version=version,
                                  source=digest,address=[lo,hi])
                    assert s.authorize(path,contract,s.sign(contract,KEY),KEY)=="accepted"
                    r=s.candidate(contract,text)
                    assert r["value"]==t and r["address"]==[lo,hi] and r["kind"]=="text"
                    assert r["raw"]==hash_of(t) and r["source"]==hash_of([version,text])
                    if version==2:
                        assert old[task]["value"]==r["value"] and old[task]["address"]!=r["address"]
                        assert not s.read(path,task,old[task],KEY)
                        assert s.publish(path,task,old[task],KEY)=="held"
                        counts["stale_moved"]+=1
                        x,y=decoys[task]
                        assert text[x:y]==t and x!=lo
                        assert s.publish(path,task,mutated(r,address=[x,y]),KEY)=="held"
                        counts["equal_text_decoy_held"]+=1
                    # Natural duplicate if any, including overlapping occurrences.
                    other=text.find(t)
                    if other==lo:other=text.find(t,lo+1)
                    if version==1 and other>=0:
                        assert text[other:other+len(t)]==t
                        assert s.publish(path,task,mutated(r,address=[other,other+len(t)]),KEY)=="held"
                        counts["natural_duplicate_held"]+=1
                    for wrong in (mutated(r,value=t+"!",raw=hash_of(t+"!")),
                                  mutated(r,contract="0"*64),mutated(r,source="0"*64)):
                        assert s.publish(path,task,wrong,KEY)=="held"
                        counts["mutants_held"]+=1
                    if task==first:
                        mode="before" if version==1 else "after"
                        assert child(path,task,r,mode)==(77 if version==1 else 93)
                        if version==1:assert not s.read(path,task,r,KEY)
                        counts["exits"]+=1
                    assert s.publish(path,task,r,KEY)==("reuse" if task==first and version==2 else "publish")
                    assert s.read(path,task,r,KEY) and s.publish(path,task,r,KEY)=="reuse"
                    old[task]=r;counts["observations"]+=1;traces.append((task,version,r["digest"]))
                for task in negative:
                    assert s.publish(path,task,mutated(old[first],task=task),KEY)=="held"
                    counts["no_answer_forgery_held"]+=1
            base.set_grant(path,first,False)
            assert not s.read(path,first,old[first],KEY)
            base.set_grant(path,first,True)
            assert not s.read(path,first,old[first],KEY)
            counts["revoked_restored"]+=1
            for task in tasks.keys()-{first}:
                assert s.read(path,task,old[task],KEY)
                counts["siblings_current"]+=1
    return dict(counts=dict(counts),digest=hash_of(sorted(traces)),cpu_s=time.process_time()-start,wall_s=time.perf_counter()-wall)


def main(source,dest):
    start=datetime.datetime.now(datetime.timezone.utc).isoformat()
    raw=Path(source).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==PIN
    chosen,screen=prepare(json.loads(raw)["data"])
    a,b=replay(chosen),replay(chosen,True);n=len(chosen);c=a["counts"];total=c.get("observations",0)
    gates=[screen["documents"]==11567 and screen["questions"]==83568 and n==24,
           total>=96 and c.get("no_answer_forgery_held",0)>=48,
           c.get("stale_moved",0)==total//2 and c.get("equal_text_decoy_held",0)==total//2,
           c.get("mutants_held",0)==3*total and c.get("revoked_restored",0)==n and c.get("siblings_current",0)==total//2-n,
           c.get("exits",0)==48,
           c==b["counts"] and a["digest"]==b["digest"] and max(a["wall_s"],b["wall_s"])<=180]
    out=dict(started_at=start,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
             source_sha256=PIN,selected=n,screen=screen,forward=a,reverse=b,gates=gates)
    Path(dest).write_text(json.dumps(out,indent=2,sort_keys=True)+"\n");print(json.dumps(out,indent=2))


if __name__=="__main__":
    main(*sys.argv[1:])
