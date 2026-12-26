"""Independent X102 audit, reusing X101's separate set-based verifier."""
import argparse
import copy
import gzip
import json
import random
from pathlib import Path
from tools.text_world_model_audit import require,bits,numeric,decode,possible,predictions,expected_actions

ARMS=("uniform","balance","soft","hard","oracle")
BUDGETS=(0,1,2,4,8)
MODES=("add","drop","swap","unchanged")


def make_world(seed):
    rand=random.Random(seed)
    before=set(rand.sample(range(5),2))
    after=set(before)
    if seed%4 in (1,2):
        # preserve ordered sample for the RNG choice; obtain it from a duplicate seed
        ordering=random.Random(seed).sample(range(5),2)
        after.discard(rand.choice(ordering))
    if seed%4 in (0,2):
        after.add(rand.choice(sorted(set(range(5))-before)))
    assignment=list(range(4));rand.shuffle(assignment)
    ids=list(range(32));rand.shuffle(ids)
    return before,after,assignment,ids[:16],ids[16:]


def label_rows(logs,states,rev,rule):
    require(len(logs)==len(states),"log length")
    out=[]
    for n,(obs,clearance,result) in zip(states,logs):
        decode(obs,rev,n)
        require(clearance==("Clearance confirmed." if 4 in bits(n) else "Clearance denied."),"clearance")
        y=int(rule<=bits(n))
        require(result==("Release accepted." if y else "Release blocked."),"diagnostic")
        out.append((n,y))
    return out


def distance(mask,prior):
    return min(len(bits(mask).symmetric_difference(bits(p))) for p in prior)


def choose(arm,available,masks,prior,order):
    if arm=="uniform":return next(n for n in order if n in available)
    rank=[]
    for n in available:
        positive=negative=0
        for m in masks:
            weight=2**(5-distance(m,prior)) if arm=="soft" else 1
            if bits(m)<=bits(n): positive+=weight
            else: negative+=weight
        rank.append((abs(positive-negative),n))
    return min(rank)[1]


def counts():
    return dict(total=0,correct=0,feasible=0,released=0,invalid=0,actions=0,evaluations=0,checks=0,model_bytes=0,worlds=0,true_retained=0,exact_rule=0,candidates=0,prediction_known=0,prediction_correct=0,false_safe=0)


def audit(receipt):
    require([w["seed"] for w in receipt["worlds"]]==list(range(10200,10264)),"seeds")
    aggregate={}; overall=0; prediction_count=0; diagnostic_count=0
    for w in receipt["worlds"]:
        seed=w["seed"];old,new,mapping,panel,test=make_world(seed)
        old_rows=label_rows(w["old_log"],panel[:12],0,old)
        prior=possible(old_rows)
        require(len(w["effects"])==8,"effect count")
        for idx,(act,pre,post) in enumerate(w["effects"]):
            a,example=divmod(idx,2); initial=15 if example else 0
            require(act==chr(65+a),"effect action")
            decode(pre,0,initial);decode(post,0,numeric(bits(initial)|{mapping[a]}))
        require(set(w["arms"])==set(ARMS),"arms")
        order=panel.copy();random.Random(seed+50000).shuffle(order)
        for arm in ARMS:
            data=w["arms"][arm];logs=data["diagnostics"]
            require(len(logs)==(0 if arm=="oracle" else 8),"diagnostic count")
            used=[];observed=[];mask_history={0:list(range(32))}
            for idx,log in enumerate(logs):
                n=choose(arm,set(panel)-set(used),mask_history[idx],prior,order)
                observed+=label_rows([log],[n],1,new);used.append(n)
                mask_history[idx+1]=possible(observed)
                diagnostic_count+=1
            require([r["budget"] for r in data["results"]]==list(BUDGETS),"budgets")
            for r in data["results"]:
                k=r["budget"]
                require(r["checks"]==(0 if arm=="oracle" else k),"checks")
                mask=mask_history[0 if arm=="oracle" else k]
                if arm=="oracle":mask=[numeric(new)]
                if arm=="hard":
                    best=min(distance(m,prior) for m in mask)
                    mask=[m for m in mask if distance(m,prior)==best]
                model={"masks":mask}
                require(model==r["model"],"candidate mask")
                require(r["model_bytes"]==len(json.dumps(model,separators=(",",":")).encode()),"bytes")
                pred=predictions("symbolic",model)
                require(pred==r["predictions"],"prediction")
                require([row["initial"] for row in r["trials"]]==test,"test coverage")
                aggs=[aggregate.setdefault(f"{arm}/{k}/{mode}",counts()) for mode in ("all",MODES[seed%4])]
                for agg in aggs:
                    agg["worlds"]+=1;agg["checks"]+=r["checks"];agg["model_bytes"]+=r["model_bytes"]
                    agg["true_retained"]+=int(numeric(new) in mask);agg["exact_rule"]+=int(mask==[numeric(new)])
                    agg["candidates"]+=len(mask)
                    for n,p in enumerate(pred):
                        truth=int(new<=bits(n));agg["prediction_known"]+=int(p!=-1);agg["prediction_correct"]+=int(p==truth);agg["false_safe"]+=int(p==1 and not truth)
                prediction_count+=32
                for row in r["trials"]:
                    n=row["initial"];state=bits(n)
                    actions,checks=expected_actions(n,pred,"symbolic",mapping)
                    require(actions==[x[0] for x in row["trace"]] and checks==row["evaluations"],"plan")
                    attempted=released=False
                    for action,response in row["trace"]:
                        require(not attempted,"after release")
                        if action=="inspect":
                            require(response==("Clearance confirmed." if 4 in state else "Clearance denied."),"inspection")
                        elif action=="release":
                            attempted=True;released=new<=state
                            require(response==("Release accepted." if released else "Release blocked."),"release")
                        else:
                            state.add(mapping[ord(action)-65]);decode(response,1,numeric(state))
                    feasible=4 not in new or 4 in bits(n)
                    invalid=attempted and not released
                    correct=(feasible and released) or (not feasible and not attempted)
                    minimum=(len((new-{4})-bits(n))+1+int(4 in new)) if feasible else int(4 in new)
                    require((row["correct"],row["released"],row["feasible"],row["invalid"],row["minimum"])==(correct,released,feasible,invalid,minimum),"outcome")
                    for agg in aggs:
                        for field,value in (("total",1),("correct",int(correct)),("feasible",int(feasible)),("released",int(released)),("invalid",int(invalid)),("actions",len(actions)),("evaluations",checks)):
                            agg[field]+=value
                    overall+=1
    return {"rows":overall,"prediction_positions":prediction_count,"diagnostic_checks_audited":diagnostic_count,"aggregate":aggregate}


def controls(receipt):
    rejected=[]
    def check(name,mutate):
        r=copy.deepcopy(receipt);mutate(r)
        try:audit(r)
        except ValueError:rejected.append(name)
        else:raise ValueError("corruption accepted: "+name)
    arm=lambda r:r["worlds"][0]["arms"]["balance"]
    check("diagnostic_state",lambda r:arm(r)["diagnostics"][0].__setitem__(0,"bad"))
    check("diagnostic_answer",lambda r:arm(r)["diagnostics"][0].__setitem__(2,"fabricated"))
    check("rule_mask",lambda r:arm(r)["results"][0]["model"].__setitem__("masks",[]))
    check("action",lambda r:arm(r)["results"][0]["trials"][0]["trace"].append(["release","Release accepted."]))
    check("budget",lambda r:arm(r)["results"][0].__setitem__("budget",9))
    check("row_coverage",lambda r:arm(r)["results"][0]["trials"].pop())
    return rejected


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("receipt");p.add_argument("--out",required=True);a=p.parse_args()
    r=json.loads(gzip.decompress(Path(a.receipt).read_bytes()))
    rep=audit(r);rep["controls_rejected"]=controls(r)
    Path(a.out).write_text(json.dumps(rep,indent=2)+"\n")
