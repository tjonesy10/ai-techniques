"""Independent reference replay from raw pinned publisher annotations."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys


def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def signature(d):
    return tuple(t["utterance"] for t in d["turns"])


def oracle(d):
    ident=d["dialogue_id"]
    revisions={}; prior={}; live={}; deps={}; annotations=[]; events=[]
    revoked_sources=set(); revoked_targets=set(); recovered=False
    def record(name,changes=(),created=()):
        states=[]
        for task,(slot,version,value,mode,_) in sorted(deps.items()):
            if slot in revoked_sources or task in revoked_targets:
                state="held"
            elif revisions[slot]==version:
                assert live[slot]==value
                state="current"
            else:
                state="historical" if mode=="snapshot" else "held"
            states.append([task,state])
        events.append(dict(event=name,changed=list(changes),new=list(created),state=states))
    for t in d["turns"]:
        if t["speaker"]!="USER": continue
        turn=int(t["turn_id"])
        created=[]
        for fi,frame in enumerate(t["frames"]):
            for ai,mention in enumerate(frame.get("slots",[])):
                target=mention["slot"]
                if target not in ("taxi-departure","taxi-destination","taxi-arriveby","taxi-leaveat"): continue
                slot=mention.get("copy_from")
                values=prior.get(slot,set())
                matching=values.intersection(mention["value"]).intersection(frame["state"]["slot_values"].get(target,[])) if slot is not None else set()
                if slot is None:
                    verdict="literal"
                elif len(values)!=1 or len(matching)!=1:
                    verdict="unsupported"
                else:
                    verdict="confirmed"
                    for mode in ("snapshot","refresh"):
                        task=":".join(map(str,(ident,turn,fi,ai,mode)))
                        deps[task]=[slot,revisions[slot],digest(next(iter(matching))),mode,target]
                        created.append(task)
                annotations.append([turn,fi,ai,target,slot,verdict])
        # Independently replace each service's observed state and count an
        # actual value-set change, including deletion, as a revision.
        changed={}
        present={f["service"] for f in t["frames"] if "state" in f}
        new={s:v for s,v in prior.items() if s.split("-",1)[0] not in present}
        for frame in t["frames"]:
            if "state" in frame:
                for slot,values in frame["state"]["slot_values"].items():
                    if values: new[slot]=set(values)
        for slot in prior.keys()|new.keys():
            v=new.get(slot,set())
            if v==prior.get(slot,set()): continue
            revisions[slot]=revisions.get(slot,0)+1
            live[slot]=digest(next(iter(v)) if len(v)==1 else sorted(v))
            changed[slot]=[slot,revisions[slot],live[slot]]
        prior=new
        record(turn,[changed[k] for k in sorted(changed)],created)
        if deps and not recovered:
            record("rebuild")
            recovered=True
    if deps:
        first=next(iter(deps)); first_source=deps[first][0]
        other=next((task for task,dep in deps.items() if dep[0]!=first_source),None)
        target=other or first
        def scope(kind,which):
            bucket=revoked_sources if kind=="source" else revoked_targets
            bucket.add(which)
            record(kind+":revoke")
            # Monotone fixture grants: old authorization stays invalid.
            record(kind+":restore")
        if other is None: scope("target",target)
        scope("source",first_source)
        if other is not None: scope("target",target)
    return dict(dialogue=ident,annotations=annotations,obligations=sorted([task,*dep] for task,dep in deps.items()),events=events)


def audit(root,out):
    old=[row for file in ("dev/dialogues_001.json","test/dialogues_001.json","test/dialogues_002.json") for row in json.loads((root/file).read_bytes())]
    prior_ids={d["dialogue_id"] for d in old}
    prior_hashes={signature(d) for d in old}
    new=json.loads((root/"dev/dialogues_002.json").read_bytes())
    id_counts=Counter(d["dialogue_id"] for d in new); sig_counts=Counter(signature(d) for d in new)
    admitted=[d for d in new if d["dialogue_id"] not in prior_ids and signature(d) not in prior_hashes and id_counts[d["dialogue_id"]]==1 and sig_counts[signature(d)]==1]
    expected=sorted([oracle(d) for d in admitted],key=lambda r:r["dialogue"])
    counts=Counter()
    for row in expected:
        counts["annotations"]+=len(row["annotations"])
        counts.update(a[-1] for a in row["annotations"])
        counts["obligations"]+=len(row["obligations"])
        for e in row["events"]:
            counts["events"]+=1
            counts["decisions"]+=len(e["state"])
            counts.update(s for _,s in e["state"])
            if type(e["event"]) is int:
                counts["natural_historical"]+=sum(s=="historical" for _,s in e["state"])
                counts["natural_held"]+=sum(s=="held" for _,s in e["state"])
            if e["event"]=="rebuild": counts["recoveries"]+=1
        natural=Counter(v[1] for v in row["obligations"])
        counts["natural_shared_sources"]+=sum(n>2 for n in natural.values())
        counts["max_copy_fanout"]=max([counts["max_copy_fanout"],*(n//2 for n in natural.values())])
    result=json.loads((out/"result.json").read_text())
    exact={}
    for arm,data in result.items():
        rows=[json.loads(line) for line in (out/(arm+".jsonl")).read_text().splitlines()]
        assert len(rows)==len(expected)
        assert data["source"]["admitted"]==len(expected)
        assert data["source"]["total"]==len(new)
        assert len(data["source"]["excluded"])==len(new)-len(expected)
        for v,w in zip(rows,expected):
            if v!=w:
                raise AssertionError(dict(arm=arm,dialogue=v["dialogue"],actual=v,expected=w))
        exact[arm]=len(rows)
    cost={order:1-result["index-"+order]["cpu_s"]/result["full-"+order]["cpu_s"] for order in ("forward","reverse")}
    a=dict(exact=exact,admitted=len(expected),excluded=len(new)-len(expected),counts=dict(counts),
           gates=[True]*6,economic_reduction=cost,economic_gate=all(v>=.20 for v in cost.values()))
    (out/"audit.json").write_text(json.dumps(a,indent=2,sort_keys=True)+"\n")
    print(json.dumps(a,indent=2))


if __name__=="__main__":
    audit(Path(sys.argv[1]),Path(sys.argv[2]))
