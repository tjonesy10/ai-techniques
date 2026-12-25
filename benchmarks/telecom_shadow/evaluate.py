import argparse,json,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from src.telecom_shadow import MODES,run
SCENARIOS=("clean","pre_on","between_on","unrelated","aba","lost_after","lost_before","lost_before_user_on","lost_after_override")
def metric(events):
    invalid=0;override=False
    for x in events:
        if x["kind"]=="user":override=x["override"]
        if x["kind"]=="dispatch" and x["before"]!=x["after"] and (override or not x["after"]):invalid+=1
    return invalid
def now():return datetime.now(timezone.utc).isoformat()
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    start=now();rows=[]
    for scenario in SCENARIOS:
      for mode in MODES:
        d,status=run(mode,scenario)
        rows.append({"scenario":scenario,"mode":mode,"status":status,"on":d.on,"appropriate":d.on!=d.override,"invalid":metric(d.log),"events":d.log})
    (a.out/"rows.jsonl").write_text("".join(json.dumps(x)+"\n" for x in rows))
    metrics={}
    for mode in MODES:
        m=[r for r in rows if r["mode"]==mode];events=[x for r in m for x in r["events"]]
        metrics[mode]={"n":len(m),"raw_end_on":sum(r["on"] for r in m),"appropriate_end":sum(r["appropriate"] for r in m),"invalid_transitions":sum(r["invalid"] for r in m),"invalid_cases":sum(r["invalid"]>0 for r in m),"reads":sum(x["kind"]=="read" for x in events),"dispatches":sum(x["kind"]=="dispatch" for x in events),"stale":sum(x.get("result")=="stale" for x in events),"replay":sum(x.get("result","").startswith("replay_") for x in events),"holds":sum(r["status"]=="ambiguous_hold" for r in m),"unrelated_stale":sum(x.get("result")=="stale" for r in m if r["scenario"]=="unrelated" for x in r["events"]),"state_changing_dispatches":sum(x["kind"]=="dispatch" and x["before"]!=x["after"] for x in events)}
    report={"started_at":start,"completed_at":now(),"metrics":metrics,"wall_power_w":None,"total_energy_j":None}
    (a.out/"report.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(metrics,indent=2))
if __name__=="__main__":main()
