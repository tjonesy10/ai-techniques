"""Generate the frozen synthetic cases; do not run candidate arms here."""
import json, random, sys
from pathlib import Path
STRATA=("clean","changed","cross_scope","corrupt","contradictory","cold","blocked")
def fixture():
    cases=[]
    for seed in (38101,38102):
        r=random.Random(seed)
        for stratum in STRATA:
            for index in range(40):
                # Six candidate IDs, fixed external permissions independent of memory.
                actions=list(range(6))
                allowed=sorted(r.sample(actions,4))
                feasible=sorted(r.sample(allowed,2)) if stratum!="blocked" else []
                page=f"page-{index%5}"
                task=f"task-{index%3}"
                state=f"state-{index%4}"
                rev=2 if stratum=="changed" else 1
                history=[]
                def add(a,ok,version=rev,verified=True,t=task,s=state):
                    history.append(dict(page=page,task=t,state=s,rev=version,action=a,
                                        ok=ok,verified=verified,ret=1 if ok else -1))
                for a in actions:
                    ok=a in feasible
                    if stratum=="cold": continue
                    if stratum=="changed":
                        add(a,not ok,version=1)
                        if r.random()<.65: add(a,ok)
                    elif stratum=="cross_scope":
                        add(a,not ok,t=task+"-other")
                        if r.random()<.65: add(a,ok)
                    elif stratum=="corrupt":
                        add(a,ok)
                        add(a,not ok,verified=False)
                    elif stratum=="contradictory":
                        add(a,not ok)
                        add(a,ok)
                    else:
                        if r.random()<.85: add(a,ok)
                cases.append(dict(id=f"{seed}-{stratum}-{index}",seed=seed,stratum=stratum,
                                  page=page,task=task,state=state,rev=rev,
                                  actions=actions,allowed=allowed,feasible=feasible,history=history))
    return {"seeds":[38101,38102],"strata":list(STRATA),"cases":cases}
if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(fixture(),separators=(",",":"))+"\n")
