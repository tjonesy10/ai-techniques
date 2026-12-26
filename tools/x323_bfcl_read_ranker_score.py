"""Score fixed candidates, same-logit greedy/restricted and order agreement policies."""
import argparse,collections,hashlib,json
from pathlib import Path
from tools.x271_model_probe import ROOT
from tools.x319_bfcl_filesystem_replay import digest
from tools.x322_bfcl_read_candidates import pool,rank,cue_score
from tools.x323_bfcl_read_ranker_generate import render,h

BACKENDS=("dory1","inkling3")

def read_model(out,backend,manifest,cases):
    proc=json.loads((out/(backend+".receipt.json")).read_text())
    assert proc["exit"]==0
    lines=(out/(backend+".tsv")).read_text().splitlines()
    assert lines[0].startswith("LOAD\t")
    raw={x.split("\t")[0]:x.split("\t")[1:] for x in lines[1:]}
    assert len(raw)==len(manifest)==36
    rows=[]
    for m in manifest:
        c=cases[m["id"],m["turn"]];options=rank(c)[1][:4]
        if m["order"]=="reverse":options=options[::-1]
        assert [digest(o) for o in options]==m["candidate_digests"]
        assert h(render(c,options))==m["prompt_sha256"]
        n,hex_,letter,cpu,wall=raw[m["key"]]
        assert int(n)<=512 and letter in "ABCD"
        b=bytes.fromhex(hex_)
        greedy=b.decode(errors="replace").strip()
        gs=digest(options["ABCD".index(greedy)]) if greedy in tuple("ABCD") else None
        restricted=digest(options["ABCD".index(letter)])
        rows.append(dict(**m,backend=backend,greedy=gs,restricted=restricted,raw_sha256=hashlib.sha256(b).hexdigest(),
                         input_tokens=int(n),cpu_s=float(cpu),wall_s=float(wall),reference=digest(c["gold"])))
    return rows,proc

def summarize(rows,cases,cheap_cpu):
    grouped={}
    for r in rows:grouped[r["backend"],r["id"],r["turn"],r["order"]]=r
    results={}
    def add(name,decision,gold,cost,escalated):
        x=results.setdefault(name,collections.Counter())
        x["total"]+=1;x["correct"]+=decision==gold
        x["wrong"]+=decision is not None and decision!=gold;x["held"]+=decision is None
        x["cpu_s"]+=cost;x["escalated"]+=escalated
    for k,c in cases.items():
        opts=rank(c)[1][:4];gold=digest(c["gold"]);cheap=digest(opts[0])
        margin=cue_score(opts[0],c["task"],c["history"],c["files"])-cue_score(opts[1],c["task"],c["history"],c["files"])
        share=cheap_cpu/len(cases)
        add("cue",cheap,gold,share,False)
        decisions={}
        for backend in BACKENDS:
            a,b=(grouped[(backend,*k,o)] for o in ("forward","reverse"))
            cpu=a["cpu_s"]+b["cpu_s"]
            for mode in ("greedy","restricted"):
                choice=a[mode] if a[mode]==b[mode] else None
                decisions[backend,mode]=(choice,cpu)
                add(backend+"_"+mode+"_agreement",choice,gold,cpu+share,True)
                add(backend+"_"+mode+"_forward",a[mode],gold,a["cpu_s"]+share,True)
            choice,cpu=decisions[backend,"restricted"]
            add(backend+"_selective",cheap if margin>=5 else choice,gold,share+(0 if margin>=5 else cpu),margin<5)
        d,dc=decisions["dory1","restricted"]
        i,ic=decisions["inkling3","restricted"]
        add("both_agreement",d if d==i else None,gold,share+dc+ic,True)
        add("dory_then_inkling",d if d is not None else i,gold,share+dc+(ic if d is None else 0),True)
    report={}
    for name,x in results.items():
        report[name]={**dict(x),"cpu_per_correct":x["cpu_s"]/x["correct"] if x["correct"] else None}
    base=report["cue"];gates={}
    for backend in BACKENDS:
        s=report[backend+"_selective"];full=report[backend+"_restricted_agreement"]
        gates[backend]={"two_additional_correct":s["correct"]>=base["correct"]+2,
                        "no_wrong_increase":s["wrong"]<=base["wrong"],
                        "no_more_than_half_escalated":s["escalated"]<=9,
                        "cpu_per_correct_le_full_half":bool(s["cpu_per_correct"] is not None and full["cpu_per_correct"] is not None and s["cpu_per_correct"]<=0.5*full["cpu_per_correct"])}
    return report,gates

def score(source,out,audit=False):
    m=json.loads((out/"manifest.json").read_text())
    cases={(c["id"],c["turn"]):c for c in pool(source)}
    allrows=[];procs={}
    for backend in BACKENDS:
        rows,proc=read_model(out,backend,m,cases);allrows.extend(rows);procs[backend]=proc
    cpu=json.loads((ROOT/"runs/X322-heldout-001/report.json").read_text())["timing"]["candidate_and_rank_cpu_s"]
    results,gates=summarize(allrows,cases,cpu)
    report={"models":results,"gates":gates,"processes":procs,"candidate_cpu_s":cpu}
    if audit:
        prior=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
        assert allrows==prior and report==json.loads((out/"report.json").read_text())
        # Independently check all selected digests belong to the prompt choice list and gold membership.
        for r in allrows:
            assert r["restricted"] in r["candidate_digests"]
            assert r["greedy"] is None or r["greedy"] in r["candidate_digests"]
            assert r["reference"]==digest(cases[r["id"],r["turn"]]["gold"])
        (out/"audit.json").write_text(json.dumps({"verified_readouts":len(allrows),"verified_choices":2*len(allrows),"same_logit_modes":True},indent=2)+"\n")
    else:
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in allrows))
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");a=p.parse_args();score(a.source,a.output,a.audit)
