"""Normalize exact recipe-input references to the appliance's typed product goal."""
import hashlib,json,re,resource,sys,time
from collections import Counter,defaultdict
from pathlib import Path
from tools import x260_tandem_short as b
from tools import x261_tandem_reference as ref
from tools import x262_tandem_search as search
from tools import x262_tandem_audit as audit
from tools import x263_tandem_astar as astar
from tools import x265_tandem_bounds as old

VERBS={"oven":"baking","pot":"boiling","blender":"blending","chopping board":"chopping"}

def normalize_goal(goal,recipes,question):
    kind,loc,item=goal
    if kind!="process":return goal
    local=[(ins,out) for ins,where,out in recipes if where==loc]
    if any(out==item for ins,out in local):return goal
    name=next((n for n,xy in b.APPS.items() if xy==loc),None)
    matches={out for ins,out in local if item in ins}
    if name is not None and len(matches)==1 and re.search(r"the "+re.escape(name)+r" has started "+VERBS[name]+r" the "+re.escape(item)+r'(?=\s+\(completion|\s+and |")',question):
        return kind,loc,matches.pop()
    raise b.Unsupported("unresolved process goal reference: "+str(goal))

def goals(p):
    w=b.parse_world(p)
    question=b.section(p,"Question","Options")
    return [normalize_goal(g,w.recipes,question) for g in b.parse_goal(p)]

def independent_goals(p):
    # Independent alias logic: extract quoted source clause by exact grammar,
    # select only a single matching recipe row. Basic parser/recipe shared.
    text=re.search(r'"([^"]+)"',b.section(p,"Question","Options"))[1]
    typed=b.parse_goal(p);recipes,_=b.parse_recipe(p)
    out=[]
    for kind,loc,item in typed:
        if kind!="process":out.append((kind,loc,item));continue
        rows=[r for r in recipes if r[1]==loc]
        if item in [r[2] for r in rows]:out.append((kind,loc,item));continue
        pattern=r"the (oven|pot|blender|chopping board) has started (baking|boiling|blending|chopping) the (.+?)(?: \(completion also satisfies this condition\)| and (?=the chef is holding|counter \(|at least one shared counter)|$)"
        matching=[m for m in re.finditer(pattern,text) if b.APPS[m[1]]==loc and VERBS[m[1]]==m[2] and m[3]==item]
        outputs=set(r[2] for r in rows if item in r[0])
        if len(matching)!=1 or len(outputs)!=1:raise b.Unsupported("unresolved process goal reference: "+str((kind,loc,item)))
        out.append((kind,loc,outputs.pop()))
    return out

def select(inp,split):
    if split=="dev":return old.selected(inp)
    raw=Path(inp).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=search.INPUT_SHA:raise ValueError("input digest")
    groups=defaultdict(list)
    for line in raw.splitlines():
        r=json.loads(line)
        if b.SHORT in r["prompt"]:
            k=hashlib.sha256(r["prompt"].split("[Options]",1)[0].encode()).hexdigest()
            groups[k].append(r)
    if len(groups)!=200 or any(len(v)!=8 for v in groups.values()):raise ValueError("context census")
    if split!="fresh":raise ValueError("split")
    return [(k,sorted(groups[k],key=lambda r:r["id"])) for k in sorted(groups)[72:]]

def run(inp,split,mode,independent=False):
    results=[];rows=[]
    for k,rs in select(inp,split):
        p=rs[0]["prompt"];typed=None;error=None
        try:
            w=b.parse_world(p)
            typed=b.parse_goal(p) if mode=="baseline" else (independent_goals(p) if independent else goals(p))
            res=astar.astar(w,typed,succ=audit.successors,goal_fn=audit.goal_fn) if independent else astar.astar(w,typed)
        except (b.Unsupported,IndexError,KeyError,ValueError) as e:
            error=str(e);res={"status":"unsupported","steps":None,"error":error,"witness":[]}
        results.append({"context":k,"goals":typed,**res})
        for r in rs:
            out=None;meta=None;err=error
            try:
                options,meta=search.parse_options(r["prompt"])
                if typed is not None and error is None:
                    sim=ref.simulate if independent else search.c.simulate
                    out={letter:sim(r["prompt"],prog,typed) for letter,prog in options.items()}
            except (b.Unsupported,IndexError,KeyError,ValueError) as e:err=str(e)
            choice,fast=search.choice(out,meta,res)
            rows.append(dict(id=r["id"],context=k,outcomes=out,meta=meta,choice=choice,fastest=fast,error=err))
    return dict(search=results,rows=rows)

def check(inp,split,keyfile,basefile,candfile):
    start=time.process_time()
    raw=Path(keyfile).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=audit.KEY_SHA:raise ValueError("key digest")
    keys={r["id"]:r for r in map(json.loads,raw.splitlines())}
    base=json.loads(Path(basefile).read_bytes());cand=json.loads(Path(candfile).read_bytes())
    alternate=json.loads(json.dumps(run(inp,split,"candidate",independent=True)))
    base_alt=json.loads(json.dumps(run(inp,split,"baseline",independent=True)))
    if cand!=alternate or base!=base_alt:raise ValueError("independent receipt mismatch")
    bs={s["context"]:s for s in base["search"]};cs={s["context"]:s for s in cand["search"]}
    groups=select(inp,split)
    br={r["id"]:r for r in base["rows"]};cr={r["id"]:r for r in cand["rows"]}
    if not len(groups)*8==len(br)==len(cr) or set(br)!=set(cr):raise ValueError("census")
    counts=Counter();strata=defaultdict(Counter);pairs=defaultdict(list);changed={}
    for k,rs in groups:
        p=rs[0]["prompt"];changed[k]=bs[k]["goals"]!=cs[k]["goals"]
        if not changed[k] and bs[k]!=cs[k]:raise ValueError("unchanged goal changed search receipt")
        counts["goal_changed_contexts"]+=changed[k]
        w=b.parse_world(p)
        for row in (bs[k],cs[k]):
            if row["status"]=="goal":
                if len(row["witness"])!=row["steps"] or not audit.replay(w,[(g[0],tuple(g[1]) if isinstance(g[1],list) else g[1],g[2]) for g in row["goals"]],row["witness"]):raise ValueError("invalid witness")
                counts["witnesses"]+=1
    for ident,row in cr.items():
        src=keys[ident];old_row=br[ident];removed=src["condition"]=="removed"
        if src["condition"] not in ("removed","retained") or row["meta"]!=src["meta_letter"] or old_row["meta"]!=src["meta_letter"]:raise ValueError("source label metadata")
        def correct(r):return r["choice"] is not None and ((r["choice"]==r["meta"])==removed)
        def false_meta(r):return r["choice"] is not None and r["choice"]==r["meta"] and not removed
        c=correct(row);o=correct(old_row)
        if not changed[row["context"]] and row!=old_row:raise ValueError("unchanged goal changed decision")
        for t in (counts,strata["changed" if changed[row["context"]] else "unchanged"],strata[src["condition"]]):
            t.update(n=1,answered=int(row["choice"] is not None),correct=int(c),baseline_answered=int(old_row["choice"] is not None),baseline_correct=int(o),retained_correct=int(c and o),new_correct=int(c and not o),new_wrong=int(row["choice"] is not None and not c and row["choice"]!=old_row["choice"]),false_meta=int(false_meta(row)),baseline_false_meta=int(false_meta(old_row)),new_false_meta=int(false_meta(row) and not false_meta(old_row)))
        pairs[row["context"]].append((src["condition"],src["rotation"],c,o))
    for rs in pairs.values():
        if {(r[0],r[1]) for r in rs}!={(s,i) for s in ("retained","removed") for i in range(4)}:raise ValueError("pair")
        counts["all8"]+=all(r[2] for r in rs);counts["baseline_all8"]+=all(r[3] for r in rs)
    return dict(counts=counts,strata=strata,independent_receipts_equal=True,audit_cpu_s=time.process_time()-start,audit_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)

def main():
    mode,split,inp,*rest=sys.argv[1:]
    if mode=="audit":print(json.dumps(check(inp,split,*rest),sort_keys=True));return
    start=time.process_time();obj=run(inp,split,mode)
    data=json.dumps(obj,sort_keys=True,separators=(",",":")).encode()
    Path(rest[0]).write_bytes(data)
    print(json.dumps(dict(process_cpu_s=time.process_time()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipt_sha256=hashlib.sha256(data).hexdigest())))
if __name__=="__main__":main()
