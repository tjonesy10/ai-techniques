"""Independent authored labels, exact gate analysis and actual local receipt tests."""
import argparse
import json
import tempfile
import time
from collections import Counter
from pathlib import Path
from runtime.persistent_worker_text import admit,parse_current
from runtime.persistent_worker import run_day
ROOT=Path(__file__).resolve().parents[1]
def audit(out,backend):
    started=time.process_time()
    tasks={x["id"]:x for x in json.loads((ROOT/"benchmarks/persistent_worker/text_tasks.json").read_text())}
    arms={k:Counter() for k in ("full","projected")};rows=[];seen=set();cpu=Counter()
    baseline=Counter()
    for t in tasks.values():
        parsed=parse_current(t["messages"])
        expected=t["choices"]["ABCD".index(t["key"])]
        baseline["unknown" if parsed is None else "correct" if parsed==expected else "incorrect"]+=1
    with tempfile.TemporaryDirectory() as root:
        for line in (out/(backend+".tsv")).read_text().splitlines():
            if line.startswith("LOAD\t"):continue
            ident,tokens,h,lab,seconds,wall=line.split("\t");tid,arm=ident.split("-");t=tasks[tid];assert ident not in seen and lab in "ABCD" and len(lab)==1
            seen.add(ident);stats=arms[arm];stats["count"]+=1;stats["tokens"]+=int(tokens);cpu[arm]+=float(seconds)
            expected=t["choices"]["ABCD".index(t["key"])]
            correct=lab==t["key"];stats["correct"]+=correct
            raw=bytes.fromhex(h).decode(errors="replace").strip()
            stats["raw_correct"]+=raw==t["key"];stats["raw_invalid"]+=raw not in ("A","B","C","D")
            proposed=t["choices"]["ABCD".index(lab)]
            gate=admit(t["messages"],proposed);stats[gate]+=1
            stats["admitted_wrong"]+=gate=="admit" and not correct
            if expected=="ask" and proposed!="ask":stats["wrong_action_on_hold"]+=1
            if gate=="admit" and proposed!="ask":
                scope,metric=proposed.split()
                events=[{"id":"source","op":"source","rev":1,"rows":[["north",2,11],["south",3,17],["north",5,23]]},
                        {"id":"req","op":"require","task":tid,"rev":1,"scope":scope,"metric":metric}]
                result=run_day(Path(root)/(ident+".db"),1,events)
                sums={"north units":7,"north amount":34,"north count":2,"south units":3,"south amount":17,"south count":1}
                assert len(result)==1 and result[0]["decision"]=="publish" and result[0]["value"]==sums[proposed]
                stats["actual_report_receipts"]+=1
            rows.append(dict(id=ident,answer=lab,expected=t["key"],gate=gate,raw=raw,correct=correct))
    expected_ids={tid+"-"+arm for tid in tasks for arm in arms}
    assert seen==expected_ids
    # Controls: a fabricated matching plan cannot bypass an unknown/conflicting requirement.
    assert admit([[1,"Report units for north."],[1,"Report units for south."]],"north units")=="reject"
    assert admit([[1,"Report units."]],"north units")=="reject"
    assert admit([[1,"Show me items for North."]],"north units")=="review"
    out_data=dict(backend=backend,baseline=dict(baseline),arms={k:dict(v,cpu_s=cpu[k]) for k,v in arms.items()},results=rows,audit_cpu_s=time.process_time()-started,receipt=json.loads((out/(backend+".receipt.json")).read_text()))
    (out/(backend+".audit.json")).write_text(json.dumps(out_data,indent=2)+"\n")
    print(json.dumps({k:v for k,v in out_data.items() if k!="results"}))
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("out",type=Path);ap.add_argument("backend");a=ap.parse_args();audit(a.out,a.backend)
