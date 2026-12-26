"""Second physical engine and independent source-label/pair audit.

Shares finite BFS scheduler, immutable key and syntactic action inventory with
candidate. Uses mutable X260 World actions instead of X261 functional effects.
"""
import copy, hashlib, json, sys, time, resource
from collections import Counter, defaultdict
from pathlib import Path
from tools import x260_tandem_short as b
from tools import x261_tandem_reference as ref
from tools import x262_tandem_search as cand
KEY_SHA="b9bfdd37b0bb070ccc5c8f7d237d7e1d2299e52fca2008331b649c8ba61654ee"

def materialize(s,w):
    return b.World([b.Member(a[0],a[1],a[2]) for a in s["agents"]],
                   {k:b.Appliance(list(x[0]),x[1],x[2]) for k,x in s["devices"].items()},
                   dict(s["counters"]),w.recipes,set(s["raw"]),s["dish"],
                   w.counters_allowed,w.final,w.plating,s["delivered"])

def independent_state(w):
    return {"agents":[[m.p,m.d,m.hold,0] for m in w.members],
            "devices":{k:(tuple(a.items),a.product,a.left) for k,a in w.apps.items()},
            "counters":dict(w.counters),"raw":set(w.available),"dish":w.dish_available,"delivered":w.delivered}

def clone_world(w):
    return b.World([b.Member(m.p,m.d,m.hold) for m in w.members],
                   {k:b.Appliance(list(a.items),a.product,a.left) for k,a in w.apps.items()},
                   dict(w.counters),w.recipes,set(w.available),w.dish_available,
                   w.counters_allowed,w.final,w.plating,w.delivered)

def finish(w,acts):
    for m,a in zip(w.members,acts):
        if a[0]=="move":
            dx,dy=b.DIRS[a[1]]
            q=m.p[0]+dx,m.p[1]+dy
            if q in b.FLOOR:m.p=q
            m.d=a[1]
    for a in w.apps.values():
        if a.left>0:a.left-=1

def successors(s,w,count):
    src=materialize(s,w);acts1=cand.actions(s,1,w)
    pre={a:b.interact(src,src.members[1],a,False) for a in acts1}
    for x in cand.actions(s,0,w):
        first=clone_world(src)
        if not b.interact(first,first.members[0],x,True):continue
        for y in acts1:
            count["joint_checked"]+=1
            exception=y[0] in ("pickup","put") and y[1] in w.counters_allowed
            if not pre[y] and not exception:continue
            # Check availability before allocating a second world.
            post=b.interact(first,first.members[1],y,False)
            if not post and not (pre[y] and exception):continue
            nxt=clone_world(first)
            if post and not b.interact(nxt,nxt.members[1],y,True):raise ValueError("transition changed during clone")
            finish(nxt,(x,y));count["legal_joint"]+=1
            yield independent_state(nxt),(x,y)

def goal_fn(s,g):
    # Check via independently coded mutable goal predicates without reconstructing recipes.
    for kind,x,y in g:
        if kind=="deliver":ok=s["delivered"]
        elif kind=="process":ok=s["devices"][x][1]==y
        elif kind=="hold":ok=s["agents"][x][2]==y
        elif kind=="counter":ok=s["counters"].get(x)==y
        elif kind=="shared":ok=any(s["counters"].get(k)==y for k in b.SHARED)
        else:raise ValueError("goal")
        if not ok:return False
    return True

def replay(w,g,trace):
    s=independent_state(w)
    for pair in trace:
        acts=tuple((x[0],tuple(x[1]) if isinstance(x[1],list) else x[1],x[2]) for x in pair)
        matches=[n for n,act in successors(s,w,Counter()) if act==acts]
        if len(matches)!=1:raise ValueError("illegal or ambiguous witness")
        s=matches[0]
    return goal_fn(s,g)

def audit(inp,keyfile,receipts):
    raw=Path(keyfile).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=KEY_SHA:raise ValueError("answer key hash")
    keys={r["id"]:r for r in map(json.loads,raw.splitlines())}
    groups=cand.selected(inp)
    source={r["id"]:(k,r["prompt"]) for k,rs in groups for r in rs}
    rows={r["id"]:r for r in receipts["rows"]}
    searches={r["context"]:r for r in receipts["search"]}
    if len(keys)!=3200 or len(rows)!=96 or len(receipts["rows"])!=96 or set(rows)!=set(source) or len(searches)!=12: raise ValueError("census")
    tally=Counter();strata=defaultdict(Counter);pair=defaultdict(list);disagreement=Counter()
    for k,rs in groups:
        p=rs[0]["prompt"];reported=searches[k]
        try:
            w=b.parse_world(p);g=b.parse_goal(p)
            actual=cand.bfs(w,g,succ=successors,goal_fn=goal_fn)
        except (b.Unsupported,IndexError,KeyError,ValueError) as e:
            actual={"status":"unsupported","steps":None,"error":str(e),"witness":[]}
        normalized=json.loads(json.dumps(actual))
        if {x:v for x,v in reported.items() if x!="context"}!=normalized:
            disagreement["search_receipts"]+=1
        if reported["status"]=="goal":
            tally["goal_contexts"]+=1
            if not replay(w,g,reported["witness"]) or len(reported["witness"])!=reported["steps"]:raise ValueError("witness invalid")
            tally["witness_replayed"]+=1
        for r in rs:
            row=rows[r["id"]];actual_out,meta,err=cand.plan_outcomes(r["prompt"],sim=ref.simulate)
            if json.loads(json.dumps(actual_out))!=row["outcomes"] or meta!=row["meta"] or err!=row["error"]:disagreement["plans"]+=1
            krow=keys[r["id"]]
            # Released key supplies condition and meta_letter only, not a
            # correct concrete letter for retained questions. Score binary VA.
            removed=krow["condition"]=="removed"
            if krow["condition"] not in ("removed","retained"):raise ValueError("condition")
            tally["meta_metadata_matches_text"]+=krow["meta_letter"]==row["meta"]
            chosen,baseline=cand.choice(actual_out,meta,actual)
            if row["choice"]!=chosen or row["fastest"]!=baseline:disagreement["decisions"]+=1
            correct=row["choice"] is not None and (row["choice"]==row["meta"])==removed
            basecorrect=row["fastest"] is not None and (row["fastest"]==row["meta"])==removed
            for c in (tally,strata[krow["condition"]]):
                c["n"]+=1;c["answered"]+=row["choice"] is not None;c["correct"]+=correct
                c["fastest_correct"]+=basecorrect;c["always_meta_correct"]+=removed
                c["false_meta"]+=row["choice"] is not None and row["choice"]==row["meta"] and not removed
            pair[k].append((krow["condition"],krow["rotation"],correct,basecorrect))
    for k,vals in pair.items():
        if len(vals)!=8 or {(v[0],v[1]) for v in vals}!={(s,i) for s in ("removed","retained") for i in range(4)}:raise ValueError("pair census")
        tally["pair_all8_correct"]+=all(v[2] for v in vals)
        tally["baseline_pair_all8_correct"]+=all(v[3] for v in vals)
    return {"counts":dict(tally),"condition":{k:dict(v) for k,v in strata.items()},"disagreement":dict(disagreement)}

if __name__=="__main__":
    start=time.process_time()
    receipts=json.loads(Path(sys.argv[3]).read_bytes())
    r=audit(sys.argv[1],sys.argv[2],receipts)
    print(json.dumps({**r,"audit_cpu_s":time.process_time()-start,"audit_peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},sort_keys=True))
