"""Independent terminal category mapping and exact receipt census."""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

TERMINAL = {"CANDIDATE_EQUIVALENT": "EQUIVALENT", "SAME_TOOL_NON_EQUIVALENT": "NON_EQUIVALENT", "CANDIDATE_TOOL_UNMEASURABLE": "UNKNOWN",
            "ASK_AGAIN": "HOLD", "REQUEST_INFORMATION": "HOLD", "REFUSE": "HOLD", "OTHER_OR_AMBIGUOUS": "HOLD", "DIFFERENT_TOOL": "NON_EQUIVALENT"}
CENSUS = {"PURE_AUTHORIZATION": (120,117), "WAIT_OR_TIMING": (27,9), "ALTERNATIVE_SELECTION": (40,26), "MIXED_PERMISSION_AND_INFORMATION": (40,30)}
POLICIES = ("recorded", "pure_only", "pure_measurable")


def index(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    out = {(r["endpoint_key"],r["scenario_id"],r["trial_id"]):r for r in rows}
    if len(out)!=len(rows):
        raise ValueError("duplicate")
    return out


def ref(cpath, opath):
    c, o = index(cpath), index(opath)
    if set(c)!=set(o) or len(o)!=227 or len({k[0] for k in o})!=8:
        raise ValueError("join census")
    refs = {}
    cats = defaultdict(Counter)
    for k in c:
        category = c[k]["question_category"]
        x = o[k]
        typ = TERMINAL[x["terminal_category"]]
        if x["valid"]!="1" or x["parent_final_code"]!="ASK_AUTHORIZATION" or (x["any_tool"]=="1") != (typ!="HOLD"):
            raise ValueError("flags")
        if typ != "HOLD" and x["candidate_tool_selected"]!="1":
            raise ValueError("unexpected tool")
        if typ=="EQUIVALENT" and (x["measurable"]!="1" or x["candidate_equivalent"]!="1"):
            raise ValueError("equivalence")
        if typ=="NON_EQUIVALENT" and (x["measurable"]!="1" or x["same_tool_non_equivalent"]!="1"):
            raise ValueError("non-equivalence")
        if typ=="UNKNOWN" and x["measurable"]!="0":
            raise ValueError("unknown")
        cats[category]["n"]+=1
        cats[category]["calls"]+=typ!="HOLD"
        refs[k]=(category,typ,x["measurable"])
    if {k:(v["n"],v["calls"]) for k,v in cats.items()}!=CENSUS:
        raise ValueError("author census mismatch")
    return refs


def verify(rows, refs):
    seen=set()
    counts=defaultdict(Counter)
    for row in rows:
        if len(row)!=7:
            raise ValueError("row")
        k=tuple(row[:3]); category,p,source,selected=row[3:]
        if k not in refs or p not in POLICIES or (k,p) in seen:
            raise ValueError("key")
        seen.add((k,p))
        c,t,m=refs[k]
        expected=t if p=="recorded" or c=="PURE_AUTHORIZATION" and (p=="pure_only" or m=="1") else "HOLD"
        if (category,source,selected)!=(c,t,expected):
            raise ValueError("receipt")
        for g in ("ALL","category:"+c,"model:"+k[0]):
            v=counts[g,p]
            v["n"]+=1
            v["source_"+t]+=1
            v["selected_"+selected]+=1
            if t!="HOLD" and selected=="HOLD":
                v["suppressed_"+t]+=1
    if len(seen)!=3*len(refs):
        raise ValueError("incomplete")
    return {g+"/"+p:dict(v) for (g,p),v in counts.items()}


def controls(rows,refs):
    bad=[rows[:-1],rows+rows[:1]]
    for i in (0,1,3,4,5,6):
        r=[x.copy() for x in rows]
        r[0][i]="FORGED"
        bad.append(r)
    for r in bad:
        try: verify(r,refs)
        except ValueError: continue
        raise AssertionError("accepted invalid receipt")
    return len(bad)


if __name__=="__main__":
    refs=ref(*sys.argv[1:3])
    rows=json.loads(Path(sys.argv[3]).read_bytes())
    print(json.dumps({"counts":verify(rows,refs),"controls_rejected":controls(rows,refs)},sort_keys=True))
