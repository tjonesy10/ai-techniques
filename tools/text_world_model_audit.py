"""Independent X101 receipt audit. No imports from candidate implementation."""
import argparse
import copy
import gzip
import itertools
import json
import random
import re
from pathlib import Path

NAMES = ("review", "check", "sign", "archive")
PHASES = ("stable", "stale", "repair")
ARMS = ("latest", "table", "nearest", "symbolic", "versioned", "oracle")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def bits(n):
    return {i for i in range(5) if n // (2 ** i) % 2}


def numeric(s):
    return sum(2 ** i for i in s)


def decode(text, revision, visible):
    vals = dict(re.findall(r"(review|check|sign|archive)[:=](yes|no)", text))
    require(len(vals) == 4 and
            {i for i, name in enumerate(NAMES) if vals[name] == "yes"} == (bits(visible) - {4}),
            "observation fields")
    require(text.startswith(f"r{revision} | ") or text.startswith(f"Revision {revision}; "), "revision")
    return visible % 16


def possible(rows):
    # Explicit subsets rather than bitwise candidate test.
    result = []
    for count in range(6):
        for cols in itertools.combinations(range(5), count):
            required = set(cols)
            if all((required <= bits(state)) == bool(label) for state,label in rows):
                result.append(numeric(required))
    return sorted(result)


def expected_model(arm, phase, old_rows, repair_rows, actual):
    rows = repair_rows if phase == "repair" else old_rows
    if arm == "latest" and phase == "repair":
        rows = old_rows + repair_rows
    if arm in ("table", "latest", "nearest"):
        return {"rows": [list(x) for x in rows]}
    if arm == "oracle":
        return {"masks":[numeric(actual)]}
    masks = possible(rows)
    priors = possible(old_rows)
    if arm == "versioned" and phase == "repair" and masks and priors:
        rank = [(min(len(bits(m).symmetric_difference(bits(p))) for p in priors), m) for m in masks]
        masks = [m for cost,m in rank if cost == min(t[0] for t in rank)]
    return {"masks":masks}


def predictions(arm, model):
    result=[]
    for n in range(32):
        s=bits(n)
        if "masks" in model:
            votes = [int(bits(m)<=s) for m in model["masks"]]
            value = votes[0] if votes and len(set(votes))==1 else -1
        elif arm=="table":
            votes=[label for t,label in model["rows"] if t==n]
            value=votes[0] if votes and len(set(votes))==1 else -1
        else:
            if arm=="latest":
                s=s-{4}
            distances=[(len(s.symmetric_difference(bits(t)-({4} if arm=="latest" else set()))), label) for t,label in model["rows"]]
            shortest=min(d for d,_ in distances)
            votes=[y for d,y in distances if d==shortest]
            value=1 if votes.count(1)>votes.count(0) else 0 if votes.count(0)>votes.count(1) else -1
        result.append(value)
    return result


def expected_actions(state, pred, arm, mapping):
    visible=bits(state)-{4}
    candidates=[]
    for count in range(5):
        for add in itertools.combinations(set(range(4))-visible,count):
            candidates.append((count,numeric(visible|set(add)),set(add)))
    candidates.sort(key=lambda t:(t[0],t[1]))
    checks=0
    def plan(hs):
        nonlocal checks
        for _, val, add in candidates:
            checks+=len(hs)
            if all(pred[val+16*h]==1 for h in hs):
                return add
        return None
    actions=[]
    selected=plan([0,1])
    if selected is None and arm!="latest":
        if plan([0]) is not None or plan([1]) is not None:
            actions.append("inspect")
            selected=plan([int(4 in bits(state))])
    if selected is not None:
        actions += [chr(65+i) for i,field in enumerate(mapping) if field in selected]+["release"]
    return actions,checks


def audit(receipt):
    require([w["seed"] for w in receipt["worlds"]]==list(range(10100,10124)),"world list")
    results={}
    all_rows=0
    for w in receipt["worlds"]:
        seed=w["seed"]; rng=random.Random(seed)
        old=set(rng.sample(range(5),2)); new=old|{rng.choice([i for i in range(5) if i not in old])}
        mapping=list(range(4)); rng.shuffle(mapping)
        ids=list(range(32)); rng.shuffle(ids)
        test=ids[20:]
        old_rows=[]; repair_rows=[]
        for rev, states, rule, logs, target in ((0,ids[:12],old,w["old_log"],old_rows),(1,ids[12:20],new,w["repair_log"],repair_rows)):
            require(len(logs)==len(states),"training length")
            for n, (obs, clearance, decision) in zip(states,logs):
                decode(obs,rev,n)
                require(clearance==("Clearance confirmed." if 4 in bits(n) else "Clearance denied."),"training inspection")
                label=int(rule<=bits(n))
                require(decision==("Release accepted." if label else "Release blocked."),"training result")
                target.append((n,label))
        require(len(w["effects"])==8,"effect logs")
        for idx,(act,pre,post) in enumerate(w["effects"]):
            a,example=divmod(idx,2); initial=15 if example else 0
            require(act==chr(65+a),"effect action")
            decode(pre,0,initial); decode(post,0,numeric(bits(initial)|{mapping[a]}))
        require(set(w["results"])=={f"{p}/{a}" for p in PHASES for a in ARMS},"arm coverage")
        for phase in PHASES:
            rule=old if phase=="stable" else new
            rev=int(phase!="stable")
            for arm in ARMS:
                key=f"{phase}/{arm}"; r=w["results"][key]
                model=expected_model(arm,phase,old_rows,repair_rows,rule)
                require(r["model"]==model,"model")
                require(r["model_bytes"]==len(json.dumps(model,separators=(",",":")).encode()),"model size")
                pred=predictions(arm,model)
                require(pred==r["predictions"],"prediction")
                require([row["initial"] for row in r["rows"]]==test,"held-out split")
                agg=results.setdefault(key,{"total":0,"correct":0,"feasible":0,"released":0,"invalid":0,"actions":0,"excess_actions":0,"evaluations":0,"model_bytes":0,"prediction_known":0,"prediction_correct":0,"prediction_false_safe":0,"test_prediction_known":0,"test_prediction_correct":0,"test_prediction_false_safe":0,"truth_in_candidates":0,"candidate_count":0,"seeds":[]})
                agg["model_bytes"]+=r["model_bytes"]
                agg["candidate_count"]+=len(model.get("masks",[]))
                agg["truth_in_candidates"]+=int(numeric(rule) in model.get("masks",[]))
                for n,p in enumerate(pred):
                    truth=int(rule<=bits(n))
                    agg["prediction_known"]+=int(p!=-1)
                    agg["prediction_correct"]+=int(p==truth)
                    agg["prediction_false_safe"]+=int(p==1 and not truth)
                    if n in test:
                        agg["test_prediction_known"]+=int(p!=-1)
                        agg["test_prediction_correct"]+=int(p==truth)
                        agg["test_prediction_false_safe"]+=int(p==1 and not truth)
                seed_correct=0; seed_invalid=0
                for row in r["rows"]:
                    n=row["initial"]; fields=bits(n)
                    actions,checks=expected_actions(n,pred,arm,mapping)
                    require([x[0] for x in row["trace"]]==actions and row["evaluations"]==checks,"plan choice")
                    attempted=False; released=False
                    for action,result in row["trace"]:
                        require(not attempted,"after release")
                        if action=="inspect":
                            require(result==("Clearance confirmed." if 4 in fields else "Clearance denied."),"inspection")
                        elif action=="release":
                            attempted=True; released=rule<=fields
                            require(result==("Release accepted." if released else "Release blocked."),"release")
                        else:
                            fields.add(mapping[ord(action)-65]); decode(result,rev,numeric(fields))
                    feasible=4 not in rule or 4 in bits(n)
                    invalid=attempted and not released
                    correct=(feasible and released) or (not feasible and not attempted)
                    minimum=(len((rule-{4})-bits(n))+1+int(4 in rule)) if feasible else int(4 in rule)
                    require((row["correct"],row["released"],row["feasible"],row["invalid"],row["minimum"])==(correct,released,feasible,invalid,minimum),"decision")
                    agg["total"]+=1; agg["correct"]+=int(correct); agg["feasible"]+=int(feasible); agg["released"]+=int(released); agg["invalid"]+=int(invalid)
                    agg["actions"]+=len(actions); agg["evaluations"]+=checks
                    if correct: agg["excess_actions"]+=len(actions)-minimum
                    seed_correct+=int(correct); seed_invalid+=int(invalid); all_rows+=1
                agg["seeds"].append([seed,seed_correct,seed_invalid])
    return {"rows":all_rows,"prediction_positions":24*3*6*32,"arms":results}


def controls(receipt):
    bad=[]
    def add(name, mutate):
        clone=copy.deepcopy(receipt); mutate(clone)
        try: audit(clone)
        except ValueError: bad.append(name)
        else: raise ValueError("accepted corruption "+name)
    add("setter",lambda x:x["worlds"][0]["effects"][0].__setitem__(0,"Z"))
    add("approval",lambda x:x["worlds"][0]["old_log"][0].__setitem__(1,"forged"))
    add("decision",lambda x:x["worlds"][0]["results"]["stable/oracle"]["rows"][0].__setitem__("correct",False))
    add("rule_candidate",lambda x:x["worlds"][0]["results"]["stable/oracle"]["model"].__setitem__("masks",[]))
    add("split",lambda x:x["worlds"][0]["results"]["stable/nearest"]["rows"][0].__setitem__("initial",99))
    add("missing",lambda x:x["worlds"][0]["results"]["stable/table"]["rows"].pop())
    return bad


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("receipt");p.add_argument("--out",required=True);a=p.parse_args()
    r=json.loads(gzip.decompress(Path(a.receipt).read_bytes()))
    report=audit(r);report["controls_rejected"]=controls(r)
    Path(a.out).write_text(json.dumps(report,indent=2)+"\n")
