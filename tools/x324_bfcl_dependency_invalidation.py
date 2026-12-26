"""Counterfactual mock-world read receipts: scoped dependencies vs full-state invalidation."""
import argparse, collections, copy, json, time
from pathlib import Path
from tools.x319_bfcl_filesystem_replay import *
from tools.x321_bfcl_durable_world import restore

VARIANTS=("unchanged","visible_add","hidden_add","first_file_append","target_append_or_create",
          "cwd_change","outside_file_append","equal_byte_rewrite")

def child_keys(fs):
    return fs.children(fs.cwd)

def file_dependency(fs,name):
    key=fs.cwd+(name,)
    if key not in fs.nodes:return ["missing",name]
    return ["directory",name] if fs.nodes[key] is None else ["file",name,fs.nodes[key]]

def scoped_signature(fs,op,args):
    # Scope is part of the certificate even if two directories happen to return equal text.
    base=[fs.rootname,list(fs.cwd),op,args]
    if op=="pwd":return digest(base)
    if op=="ls":
        return digest(base+[[x for x in child_keys(fs) if args["a"] or not x.startswith(".")]])
    if op=="find":
        found=[]
        def visit(path,relative):
            for key in fs.children(path):
                p=path+(key,); label=relative+[key]
                if args["name"] is None or args["name"] in key:found.append(label)
                if fs.nodes[p] is None:visit(p,label)
        visit(fs.cwd,[])
        return digest(base+[found])
    if op=="du":
        size=sum(len(v.encode()) for p,v in fs.nodes.items() if p[:len(fs.cwd)]==fs.cwd and v is not None)
        return digest(base+[size])
    if op=="diff":return digest(base+[file_dependency(fs,args["file_name1"]),file_dependency(fs,args["file_name2"])])
    return digest(base+[file_dependency(fs,args["file_name"])])

def perturbed(fs,variant,op,args):
    f=restore(fs.snapshot())
    p=f.cwd;nodes=f.nodes
    def fresh(name):
        k=p+(name,);i=0
        while k in nodes:
            i+=1;k=p+(name+"-"+str(i),)
        return k
    local=[p+(x,) for x in f.children(p) if nodes[p+(x,)] is not None]
    if variant=="visible_add":nodes[fresh("x324-probe.txt")]="x324 mutation"
    elif variant=="hidden_add":nodes[fresh(".x324-probe")]="x324 mutation"
    elif variant=="first_file_append" and local:nodes[local[0]]+="\nx324 mutation"
    elif variant=="target_append_or_create":
        target=args.get("file_name",args.get("file_name1"))
        if type(target) is str and not any(ch in target for ch in "/\\") and target not in ("",".",".."):
            key=p+(target,)
            if key not in nodes:nodes[key]="x324 mutation"
            elif nodes[key] is not None:nodes[key]+="\nx324 mutation "+str(args.get("pattern",""))
    elif variant=="cwd_change":
        if p:f.cwd=p[:-1]
        else:
            dirs=[p+(x,) for x in f.children(p) if nodes[p+(x,)] is None]
            if dirs:f.cwd=dirs[0]
    elif variant=="outside_file_append":
        outside=[key for key,val in nodes.items() if key[:len(p)]!=p and val is not None]
        if outside:nodes[outside[0]]+="\nx324 mutation"
    elif variant=="equal_byte_rewrite" and local:
        k=local[0];nodes[k]="x"*len(nodes[k].encode())
    return f

def reference_from_flat(fs,cls):
    # Build fresh in-memory source-shaped scenario (not host files).
    def children(parent):
        contents={}
        for k in fs.children(parent):
            p=parent+(k,);v=fs.nodes[p]
            contents[k]={"type":"directory","contents":children(p)} if v is None else {"type":"file","content":v}
        return contents
    scenario={"root":{fs.rootname:{"type":"directory","contents":children(())}}}
    r=cls();r._load_scenario(scenario)
    for part in fs.cwd:
        dest=r._current_dir.contents[part];r._current_dir=dest
    return r

def run(source,out,audit=False):
    cls,directory=load_reference(source)
    rows=[];counts={m:collections.Counter() for m in ("full","scoped")}
    totals=collections.Counter();timing=collections.Counter()
    for ident,initial,turns in load_dialogues(source):
        flat=FlatFS(initial);ref=cls();ref._load_scenario(initial)
        stop=False
        for turn,calls in enumerate(turns):
            if stop:break
            for step,raw in enumerate(calls):
                try:
                    op,args=parse_call(raw,cls)
                    # Freeze original operation/state before applying the source call.
                    original=restore(flat.snapshot())
                    expected_flat=flat.operation(op,args)
                    expected=getattr(ref,op)(**args)
                    assert expected_flat==expected and flat.snapshot()==reference_snapshot(ref,directory)
                except (Unsupported,AttributeError,TypeError,SyntaxError):
                    stop=True;break
                if turn==0 or op not in READ:continue
                totals["source_read_ops"]+=1
                for variant in VARIANTS:
                    after=perturbed(original,variant,op,args)
                    ref_after=reference_from_flat(after,cls)
                    assert reference_snapshot(ref_after,directory)==after.snapshot()
                    observed=getattr(ref_after,op)(**args)
                    assert after.operation(op,args)==observed
                    safe=(after.rootname,after.cwd)==(original.rootname,original.cwd) and observed==expected
                    t=time.process_time()
                    full=digest(original.snapshot())==digest(after.snapshot())
                    timing["full_check_cpu_s"]+=time.process_time()-t
                    t=time.process_time()
                    scoped=scoped_signature(original,op,args)==scoped_signature(after,op,args)
                    timing["scoped_check_cpu_s"]+=time.process_time()-t
                    totals["variants"]+=1
                    totals["state_changed"]+=not full
                    totals["safe"]+=safe
                    totals["safe_changed"]+=safe and not full
                    totals["unsafe"]+=not safe
                    for method,decision in (("full",full),("scoped",scoped)):
                        c=counts[method]
                        c["safe_release"]+=decision and safe
                        c["false_release"]+=decision and not safe
                        c["safe_held"]+=not decision and safe
                        c["unsafe_held"]+=not decision and not safe
                    row={"id":ident,"turn":turn,"step":step,"op":op,"variant":variant,"before":digest(original.snapshot()),
                         "after":digest(after.snapshot()),"call_digest":digest([op,args]),"safe":safe,"full":full,"scoped":scoped}
                    rows.append(row)
    c=counts["scoped"];b=counts["full"]
    gates={"all_source_reads":totals["source_read_ops"]==63,
           "all_variants":totals["variants"]==63*len(VARIANTS),
           "zero_false_release":c["false_release"]==0,
           "meaningful_recovery":c["safe_release"]>=b["safe_release"]+75,
           "half_safe_held_recovered":c["safe_held"]<=b["safe_held"]*0.5,
           "cost_limit":timing["scoped_check_cpu_s"]<=2*timing["full_check_cpu_s"]}
    report={"counts":{k:dict(v) for k,v in counts.items()},"totals":dict(totals),"gates":gates,"timing":dict(timing)}
    out.mkdir(parents=True,exist_ok=True)
    if audit:
        old=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
        previous=json.loads((out/"report.json").read_text())
        assert old==rows and all(report[k]==previous[k] for k in ("counts","totals"))
        for method in counts:
            assert counts[method]["false_release"]==sum(r[method] and not r["safe"] for r in old)
            assert counts[method]["safe_release"]==sum(r[method] and r["safe"] for r in old)
        (out/"audit.json").write_text(json.dumps({"verified_rows":len(rows),"verified_policy_decisions":2*len(rows),
          "deterministic_gates_match":all(report["gates"][k]==previous["gates"][k] for k in gates if k!="cost_limit"),
          "replicate_timing":dict(timing),"replicate_cost_gate":gates["cost_limit"]},indent=2)+"\n")
    else:
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");a=p.parse_args();run(a.source,a.output,a.audit)
