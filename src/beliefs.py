"""Finite hypothesis learner. No hidden profile access, only probe observations."""
import json

def parity(profile,mask):
    return (profile&mask).bit_count()%2

def hypotheses(constraints):
    return [x for x in range(16) if all(parity(x,m)==v for m,v in constraints)]

def blank(mode,epoch):
    return {"mode":mode,"epoch":epoch,"quarantine":False,"payload":65535 if mode in ("belief","unversioned") else []}

def possible(state):
    if state["quarantine"]:
        return []
    if state["mode"] in ("belief","unversioned"):
        return [x for x in range(16) if state["payload"]&(1<<x)]
    return hypotheses(state["payload"])

def predict(state,target):
    values={parity(x,target) for x in possible(state)}
    return next(iter(values)) if len(values)==1 else None

def learn(state,mask,value):
    if state["quarantine"]:
        return
    remaining=[x for x in possible(state) if parity(x,mask)==value]
    if not remaining:
        state["quarantine"]=True
        return
    mode=state["mode"]
    if mode in ("belief","unversioned"):
        state["payload"]=sum(1<<x for x in remaining)
    elif mode in ("raw","stateless"):
        state["payload"].append([mask,value])
    elif mode=="atomic":
        # Preserve all entailed individual bits, not just observations that were singletons.
        state["payload"]=[[m,parity(remaining[0],m)] for m in (1,2,4,8)
                          if len({parity(x,m) for x in remaining})==1]
    else:
        raise ValueError(mode)

def step(mode,epoch,target,probe,audit,checkpoint,observe):
    state=json.loads(checkpoint) if checkpoint is not None else blank(mode,epoch)
    if mode=="stateless" or (mode!="unversioned" and state["epoch"]!=epoch):
        state=blank(mode,epoch)
    read=False
    if probe is not None and (audit or (not state["quarantine"] and predict(state,target) is None)):
        value=observe(probe)
        learn(state,probe,value)
        read=True
    return predict(state,target),json.dumps(state,separators=(",",":"),sort_keys=True),read
