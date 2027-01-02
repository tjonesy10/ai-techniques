"""Closed-cohort replay and fact-count partition diagnostic."""
import json
import sys
from collections import Counter,defaultdict
from pathlib import Path
from tools.x687_entailment_gate import prepare,candidate,file_sha,rows,sha,match

def controls(frozen, items, meta, input_digest, items_digest):
    if frozen["input_sha256"]!=input_digest or frozen["items_sha256"]!=items_digest or frozen["prompt_hashes"]!=meta:
        raise ValueError("source binding")
    if set(frozen["arms"])!={"1","2"}:
        raise ValueError("arms")
    for arm in frozen["arms"].values():
        ch=arm["choices"]
        if arm["exit_code"]!=0 or arm["actual"]!=24 or set(ch)!=set(meta) or not all(type(v) is bool for v in ch.values()):
            raise ValueError("choice coverage")
    if len(items)!=12 or len({x["id"] for x in items})!=12:
        raise ValueError("cohort")

def oracle(groups):
    return {"max_route_correct":sum(max(c["direct"],c["other"]) for c in groups.values()),
            "max_exact_zero_unmatched":sum(c["direct"] for c in groups.values() if c["other"]==0)}

def routes(item, frozen):
    n=len(item["leaves"])
    out={"hold_all":None,"always":candidate(item,"always"),
         "one_leaf":candidate(item,"always") if n==1 else None,
         "at_most_two":candidate(item,"always") if n<=2 else None,
         "literal":candidate(item,"literal")}
    for d in ("1","2"):
        a=frozen["arms"][d]["choices"]
        out[d]=candidate(item,d,a)
    return out

def check_prior(got, prior):
    if got!=prior:raise ValueError("prior mismatch")

def main(source,local,receipt,score):
    frozen=json.loads(receipt.read_text())
    items,meta=prepare(source,local)
    a,b=file_sha(local/"input.tsv"),file_sha(local/"items.json")
    controls(frozen,items,meta,a,b)
    proposals={i["id"]:routes(i,frozen) for i in items}
    # Candidate choices fixed before reference access.
    g={sha(r["id"]):r for r in rows(source)}
    old=json.loads(score.read_text())
    prior={r["id"]:r for r in old["rows"]}
    if set(prior)!=set(proposals) or len(old["rows"])!=12:raise ValueError("prior roster")
    records=[]; groups=defaultdict(Counter)
    for item in items:
        k=item["id"];r=g[k];m=r["meta"]
        args=(item["leaves"],item["target"],m["lisp_proof"],m["hypothesis_id"],m["intermediate_conclusions"])
        if not match(r["proof"],*args):raise ValueError("reference")
        direct=match(proposals[k]["always"],*args)
        outcomes={a:"hold" if p is None else "exact" if match(p,*args) else "unmatched" for a,p in proposals[k].items()}
        previous={"id":k,"reference_direct_all":direct,**{a:outcomes[a] for a in ("always","literal","1","2")}}
        for d in ("1","2"):
            ch=frozen["arms"][d]["choices"]
            x,y=ch[k+"-0"],ch[k+"-1"]
            previous["route"+d]="direct" if x and y else "decompose" if not x and not y else "disagree"
        check_prior(previous,prior[k])
        n=len(item["leaves"])
        groups[n]["direct" if direct else "other"]+=1
        records.append({"id":k,"leaves":n,"reference_direct_all":direct,**outcomes})
    arms=list(next(iter(proposals.values())))
    counts={a:{k:sum(r[a]==k for r in records) for k in ("exact","unmatched","hold")} for a in arms}
    for a in ("always","literal","1","2"):
        if counts[a]!={k:v for k,v in old["counts"][a].items() if k!="unavailable"}:raise ValueError("prior counts")
    # Independent recount via group totals per outcome and explicit distinct route partitions.
    for a in arms:
        c=Counter(r[a] for r in records)
        if any(counts[a][k]!=c[k] for k in counts[a]) or sum(c.values())!=12:raise ValueError("recount")
    # Deliberate receipt/control mutations, not changes to the real inputs.
    bad=0
    for corrupt in ("missing_choice","invalid_choice","input_digest","prior_result"):
        f=json.loads(json.dumps(frozen))
        try:
            if corrupt=="missing_choice":del f["arms"]["1"]["choices"][next(iter(meta))]
            if corrupt=="invalid_choice":f["arms"]["1"]["choices"][next(iter(meta))]=1
            if corrupt=="input_digest":f["input_sha256"]="0"*64
            if corrupt=="prior_result":
                p=dict(prior[records[0]["id"]]);p["always"]="INVALID"
                check_prior(prior[records[0]["id"]],p)
            else:controls(f,items,meta,a,b)
        except ValueError:bad+=1
    if bad!=4:raise ValueError("control")
    return {"rows":records,"counts":counts,"groups":{str(n):dict(direct=c["direct"],other=c["other"]) for n,c in sorted(groups.items())},
            "oracle":oracle(groups),"prior_rows_replayed":12,"corruption_controls_rejected":bad,"reserve_outputs_selected":0,"model_forwards":0,"diagnostic_gate":True}

if __name__=="__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True))
