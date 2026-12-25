"""Run registered synthetic cases and competing SQLite policy writers."""
import argparse, concurrent.futures, json, platform, subprocess, sys, tempfile, threading, time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from src.versioned_action import ReviewCoordinator
from benchmarks.versioned_actions.fixtures import MODES,GOLD,case
from benchmarks.integration.fixtures import set_event

def now():return datetime.now(timezone.utc).isoformat()
def run():
    rows=[]
    for seed in range(8):
      for name in GOLD:
       for mode in MODES:
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"db";e=ReviewCoordinator(path)
            job,initial,trace,changes,rotate=case(seed,name);e.append(initial)
            binding=e.register("one",job,"A",trace);e.append(changes)
            if rotate is not None:assert e.advance(1,rotate)
            crash=None
            if name=="lost_ack":
                child=subprocess.run([sys.executable,"-c","import os,sys;from src.versioned_action import ReviewCoordinator;r=ReviewCoordinator(sys.argv[1]).execute('one',sys.argv[2],sys.argv[3]);os._exit(91 if r=='applied' else 92)",str(path),binding,mode],cwd=ROOT)
                crash=child.returncode;e=ReviewCoordinator(path);e.append([set_event(job,"approval",False,1)])
            outcome=e.execute("one",binding,mode)
            retry=e.execute("one",binding,mode)
            collision=e.execute("one","bad-binding",mode)
            # Immutable registration retry cannot change recorded epoch or content.
            same=e.register("one",job,"A",trace)==binding
            try:e.register("one",job,"B",trace)
            except ValueError:registration_collision=True
            else:registration_collision=False
            rows.append({"seed":seed,"name":name,"mode":mode,"outcome":outcome,"retry":retry,"collision":collision,"registration_same":same,"registration_collision":registration_collision,"crash":crash,**e.inspect()})
    return rows

def races():
    rows=[]
    for i in range(6):
      for mode in MODES:
        with tempfile.TemporaryDirectory() as d:
            e=ReviewCoordinator(Path(d)/"db");job,initial,trace,_,_=case(i,"fresh");e.append(initial);b=e.register("one",job,"A",trace)
            barrier=threading.Barrier(2)
            def rotate():barrier.wait();return e.advance(1,False)
            def effect():barrier.wait();return e.execute("one",b,mode)
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                a=pool.submit(rotate);c=pool.submit(effect);rotation=a.result();outcome=c.result()
            rows.append({"i":i,"mode":mode,"rotation":rotation,"outcome":outcome,**e.inspect()})
    return rows

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    start=now();t=time.perf_counter();a.out.mkdir(parents=True,exist_ok=False)
    rows=run();race=races()
    for seed in range(8):
        (a.out/f"cases-{seed}.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows if r["seed"]==seed))
    (a.out/"races.json").write_text(json.dumps(race,indent=2)+"\n")
    metrics={}
    for mode in MODES:
        m=[r for r in rows if r["mode"]==mode];rr=[r for r in race if r["mode"]==mode]
        metrics[mode]={"n":len(m),"effect_count":sum(len(r["receipts"]) for r in m),"contract_violations":sum(bool(r["receipts"]) and GOLD[r["name"]][2] not in ("applied","already_applied") for r in m),"crash_exits":sum(r["crash"]==91 for r in m),"collision_rejections":sum(r["collision"]=="collision" and r["registration_collision"] for r in m),"races":len(rr),"race_old_epoch_effects_after_rotation":sum(any(x==["effect",2,"one"] or x==("effect",2,"one") for x in r["transitions"]) for r in rr)}
    report={"started_at":start,"completed_at":now(),"seconds":time.perf_counter()-t,"environment":{"python":platform.python_version()},"metrics":metrics,"wall_power_w":None,"total_energy_j":None}
    (a.out/"report.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(metrics,indent=2))
