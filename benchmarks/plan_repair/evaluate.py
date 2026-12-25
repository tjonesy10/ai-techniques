import argparse,json,sys,time
from datetime import datetime,timezone
from pathlib import Path
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from src.strips import parse,apply,replay,search
from src.plan_repair import whole,bridge

IDS=(17,33,47,67,83,101,127,149,167,193,233,269,319,367,419,479)
FILES=tuple(f"basic-{i}.pddl" for i in IDS)
def timed(fn):
    t=time.perf_counter_ns();r=fn();return dict(r,elapsed_ns=time.perf_counter_ns()-t)
def main(data,out):
    started=datetime.now(timezone.utc).isoformat()
    domain=(data/"domain.pddl").read_text();rows=[]
    for name in FILES:
        p=data/name;obj,init,goal,acts=parse(domain,p.read_text())
        plan=search(init,goal,acts)["plan"];assert plan is not None
        changes=[]
        for pos in sorted({0,2*(len(plan)//4)}):
            pre,tail=plan[:pos],plan[pos:]
            before=replay(init,goal,acts,pre)["state"]
            assert ("handempty",) in before
            for a in acts:
                if not a.pre<=before:continue
                s=apply(before,a)
                for b in acts:
                    if not b.pre<=s:continue
                    now=apply(s,b)
                    if now==before:continue
                    assert ("handempty",) in now
                    results={
                        "fresh":timed(lambda:search(now,goal,acts)),
                        "whole":timed(lambda:whole(now,goal,acts,tail)),
                        "tail":timed(lambda:bridge(now,goal,acts,tail,0)),
                        "bridge":timed(lambda:bridge(now,goal,acts,tail,2)),
                    }
                    changes.append({"position":pos,"event":[a.name,b.name],"results":results})
        rows.append({"file":name,"sha":sha256(p.read_bytes()).hexdigest(),"original":plan,"changes":changes})
    out.mkdir(parents=True,exist_ok=False)
    (out/"outcomes.jsonl").write_text("".join(json.dumps(r,separators=(",",":"))+"\n" for r in rows))
    (out/"meta.json").write_text(json.dumps({"started":started,"completed":datetime.now(timezone.utc).isoformat(),"domain_sha":sha256((data/"domain.pddl").read_bytes()).hexdigest()},indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();main(a.data,a.out)
