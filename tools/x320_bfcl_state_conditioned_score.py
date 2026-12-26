"""Read-only execution checks on separately reconstructed pinned mock state."""
import argparse, collections, hashlib, inspect, json
from pathlib import Path
from tools.x319_bfcl_filesystem_replay import FlatFS, READ, digest, load_reference, reference_snapshot
from tools.x320_bfcl_state_conditioned import CATALOG, TYPES, select, h

def parsed(raw, cls, alternate=False):
    try:
        text=raw.decode().strip()
        def unique(pairs):
            d={}
            for k,v in pairs:
                if k in d: raise ValueError("duplicate key")
                d[k]=v
            return d
        if alternate:
            value,end=json.JSONDecoder(object_pairs_hook=unique).raw_decode(text)
            if text[end:].strip(): return None
        else:
            value=json.loads(text,object_pairs_hook=unique)
        if type(value)!=dict or set(value)!={"name","arguments"}:return None
        name,args=value["name"],value["arguments"]
        if type(name)!=str or name not in READ or type(args)!=dict or not set(args)<=set(CATALOG[name]):return None
        if any(type(v) is not TYPES.get(k,str) and not (k=="name" and name=="find" and v is None) for k,v in args.items()):return None
        if alternate:
            sig=inspect.signature(getattr(cls,name)); final={}
            for k,p in list(sig.parameters.items())[1:]:
                if k in args:final[k]=args[k]
                elif p.default is not inspect.Parameter.empty:final[k]=p.default
                else:return None
        else:
            b=inspect.signature(getattr(cls,name)).bind(None,**args); b.apply_defaults()
            final=dict(b.arguments); del final["self"]
        return name, final
    except (UnicodeError,TypeError,ValueError):return None

def reduce(rows):
    counters={a:collections.Counter() for a in ("history","state")};costs=collections.Counter()
    for r in rows:
        a=r["arm"];c=counters[a];c["total"]+=1
        for k in ("valid","hold","exact_action","exact_result_nonerror","wrong_valid","error_result"):c[k]+=int(r[k])
        costs[a]+=r["cpu_s"]
    results={a:{"counts":dict(c),"cpu_s":costs[a],"cpu_per_exact":costs[a]/c["exact_action"] if c["exact_action"] else None} for a,c in counters.items()}
    b,s=results["history"],results["state"]
    bc,sc=b["counts"],s["counts"]
    gates={"minimum_exact":sc["exact_action"]>=8,"two_additional_exact":sc["exact_action"]>=bc["exact_action"]+2,
           "no_wrong_increase":sc["wrong_valid"]<=bc["wrong_valid"],"nonerror_result_gain":sc["exact_result_nonerror"]>=bc["exact_result_nonerror"]+2,
           "cpu_per_correct_limit":bool(s["cpu_per_exact"] is not None and b["cpu_per_exact"] is not None and s["cpu_per_exact"]<=1.25*b["cpu_per_exact"])}
    return results,gates

def score(source,out,audit):
    cls,directory=load_reference(source)
    cases={ (x["id"],x["turn"]):x for x in select(source)[0] }
    m=json.loads((out/"manifest.json").read_text())["rows"]
    raw_lines=(out/"dory1-private.tsv").read_text().splitlines();assert raw_lines[0].startswith("LOAD\t")
    raw={r.split("\t")[0]:r.split("\t")[1:] for r in raw_lines[1:]}
    prompts=dict(l.split("\t") for l in (out/"inputs.tsv").read_text().splitlines())
    assert len(raw)==len(m)==len(prompts)==24
    previous=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()] if audit else None
    rows=[]
    for idx,r in enumerate(m):
        c=cases[r["id"],r["turn"]];uid=r["uid"]
        assert bytes.fromhex(prompts[uid]).decode()==c["prompts"][r["arm"]]
        assert hashlib.sha256(bytes.fromhex(prompts[uid])).hexdigest()==r["prompt_sha256"]
        n,hextext,gen,stop,cpu,wall=raw[uid];data=bytes.fromhex(hextext)
        proposal=parsed(data,cls,audit);hold=data.strip()==b"{}"
        ref=cls();ref._load_scenario(c["initial"]);flat=FlatFS(c["initial"])
        for op,vals in c["prefix"]: assert flat.operation(op,vals)==getattr(ref,op)(**vals)
        assert flat.snapshot()==reference_snapshot(ref,directory)
        gold_action=(c["name"],c["args"])
        expected=getattr(ref,c["name"])(**c["args"])
        assert flat.operation(c["name"],c["args"])==expected
        exact=proposal==gold_action
        predicted=None;error=False
        if proposal:
            op,vals=proposal
            before=flat.snapshot()
            try:predicted=flat.operation(op,vals) if not audit else getattr(ref,op)(**vals)
            except (TypeError,ValueError,AttributeError):error=True
            assert flat.snapshot()==before==reference_snapshot(ref,directory)
            error=error or isinstance(predicted,dict) and "error" in predicted
        correct=bool(proposal and not error and predicted==expected and not (isinstance(expected,dict) and "error" in expected))
        row=dict(**r,reference_action_digest=digest(gold_action),expected_output_digest=digest(expected),
                 proposal_digest=digest(proposal) if proposal else None,predicted_output_digest=hashlib.sha256(json.dumps(predicted,ensure_ascii=False,separators=(",",":"),sort_keys=True).encode()).hexdigest() if proposal else None,
                 valid=proposal is not None,hold=hold,exact_action=exact,exact_result_nonerror=correct,
                 wrong_valid=bool(proposal and not exact),error_result=bool(error),raw_sha256=hashlib.sha256(data).hexdigest(),
                 input_tokens=int(n),generated_tokens=int(gen),stop=stop,cpu_s=float(cpu),wall_s=float(wall))
        if audit:assert row==previous[idx]
        rows.append(row)
    results,gates=reduce(rows)
    receipt=json.loads((out/"dory1.receipt.json").read_text());assert receipt["exit"]==0
    report={"models":results,"gates":gates,"process":receipt}
    if audit:
        assert report==json.loads((out/"report.json").read_text())
        (out/"audit.json").write_text(json.dumps({"verified_rows":len(rows),"separate_reference_execution":True,"alternate_parser":True},indent=2)+"\n")
    else:
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");a=p.parse_args();score(a.source,a.output,a.audit)
