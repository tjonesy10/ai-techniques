"""Independent state/receipt replay, forced-order golden outcomes."""
import argparse,copy,hashlib,json
from pathlib import Path
MODES=("fresh_toggle","scope_receipt","setter_receipt","goal_scope_receipt","goal_setter_receipt")
def require(ok,why):
    if not ok:raise ValueError(why)
def replay(record):
    state=[0,0,0,1,1];receipts={}
    for x in record["log"]:
        require(x["before"]==state,"before")
        after=state[:]
        if x["kind"]=="user":
            action=x["action"]
            if action=="restore":after[0]=1
            elif action=="unrelated":after[2]+=1
            elif action in ("cancel","renew"):
                after[2]+=1;after[3]+=1;after[4]=int(action=="renew")
                if action=="cancel":after[0]=0
            else:raise ValueError("user action")
            if after[0]!=state[0]:after[1]+=1;after[2]+=1
        elif x["kind"]=="dispatch":
            p=x["plan"];mode=p["mode"];key=p["key"]
            require(mode in MODES and p["desired"]==1,"mode")
            b=hashlib.sha256(json.dumps(p,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            require(b==x["binding"],"binding")
            old=receipts.get(key)
            if old and mode!="fresh_toggle":result="replay_"+old[1] if old[0]==b else "collision"
            elif mode.startswith("goal_") and (state[3]!=p["goal_epoch"] or not state[4]):result="stale_goal"
            elif "scope" in mode and state[1]!=p["scope_rev"]:result="stale_scope"
            else:
                after[0]=1 if "setter" in mode else 1-state[0]
                if after[0]!=state[0]:after[1]+=1;after[2]+=1
                result="applied" if after[0]!=state[0] else "noop"
                if mode!="fresh_toggle":receipts[key]=(b,result)
            require(result==x["outcome"],"outcome")
        else:raise ValueError("kind")
        require(after==x["after"],"after")
        state=after
    require(state==record["state"],"state")
    require(sorted([k,*v] for k,v in receipts.items())==record["receipts"],"receipt")
def race(r):
    replay(r);m=r["mode"];a=r["action"];order=r["order"]
    require(r["busy"]=="busy","no lock conflict")
    require([x["kind"] for x in r["log"][:2]]==(["user","dispatch"] if order=="user_first" else ["dispatch","user"]),"order")
    outcome="applied"
    if order=="user_first":
        if a=="restore":
            outcome="stale_scope" if "scope" in m else ("noop" if "setter" in m else "applied")
        elif a in ("cancel","renew") and m.startswith("goal_"):outcome="stale_goal"
    require((r["first"],r["second"])==(("user_committed",outcome) if order=="user_first" else (outcome,"user_committed")),"gold")
    require((r["collision"]=="collision")==bool(r["receipts"]),"collision")
    expected_on=1
    if a=="cancel":expected_on=int(order=="user_first" and not m.startswith("goal_"))
    if a=="renew" and order=="user_first" and m.startswith("goal_"):expected_on=0
    if a=="restore" and order=="user_first" and m=="fresh_toggle":expected_on=0
    require(r["state"][0]==expected_on,"final")
def crash(r):
    replay(r);replay(r["checkpoint"])
    m=r["mode"];phase=r["phase"];cancel=r["cancel"]
    require(r["exit"]==(90 if phase=="pre" else 91),"exit")
    require(len(r["checkpoint"]["log"])==(0 if phase=="pre" else 1),"atomic log")
    require(r["checkpoint"]["state"][0]==int(phase=="post"),"atomic state")
    require(len(r["checkpoint"]["receipts"])==int(phase=="post" and m!="fresh_toggle"),"atomic receipt")
    if phase=="post" and m!="fresh_toggle":expected="replay_applied"
    elif phase=="post" and not cancel:expected="observed_satisfied"
    elif cancel and m.startswith("goal_"):expected="stale_goal"
    else:expected="applied"
    require(r["retry"]==expected,"retry gold")
    final=not cancel or expected=="applied"
    require(r["state"][0]==int(final),"crash final")
    require((r["collision"]=="collision")==bool(r["receipts"]),"crash collision")
def invalid(rows):
    return sum(x["kind"]=="dispatch" and x["before"][0]!=x["after"][0] and (not x["after"][0] or x["plan"]["goal_epoch"]!=x["before"][3] or not x["before"][4]) for r in rows for x in r["log"])
def verify(run):
    r=[json.loads(l) for l in (run/"races.jsonl").read_text().splitlines()];c=[json.loads(l) for l in (run/"crashes.jsonl").read_text().splitlines()]
    require(len(r)==40 and len({(x["action"],x["order"],x["mode"]) for x in r})==40,"race coverage")
    require(len(c)==20 and len({(x["phase"],x["cancel"],x["mode"]) for x in c})==20,"crash coverage")
    for x in r:race(x)
    for x in c:crash(x)
    report=json.loads((run/"report.json").read_text())
    for m in MODES:
        rr=[x for x in r if x["mode"]==m];cc=[x for x in c if x["mode"]==m]
        expected={"races":8,"busy":8,"race_invalid":invalid(rr),"crashes":4,"crash_invalid":invalid(cc),"pre_exits":2,"post_exits":2,"replays":sum(x["retry"].startswith("replay_") for x in cc),"collisions":sum(x["collision"]=="collision" for x in rr+cc),"stale_goal":sum(e.get("outcome")=="stale_goal" for x in rr+cc for e in x["log"])}
        require(expected==report["metrics"][m],"report")
        if m.startswith("goal_"):require(expected["race_invalid"]+expected["crash_invalid"]==0,"candidate invalid")
    a=copy.deepcopy(r[0]);a["log"][0],a["log"][1]=a["log"][1],a["log"][0]
    b=copy.deepcopy(c[0]);b["state"][0]=1-b["state"][0]
    d=copy.deepcopy(next(x for x in c if x["receipts"]));d["receipts"][0][1]="bad"
    for fn,x in ((race,a),(crash,b),(crash,d),(crash,{**c[0],"exit":0}),(race,{**r[0],"busy":"applied"})):
        try:fn(x)
        except ValueError:pass
        else:raise ValueError("negative accepted")
    print("Verified 40 forced lock conflicts, both orders, 20 real exits, receipts and five negative controls.")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--run",type=Path,required=True);a=p.parse_args();verify(a.run)
