import json,sys,time
from pathlib import Path
from runtime.arc_programs import solve
if __name__=="__main__":
    source=Path(sys.argv[1]);tasks=json.loads(source.read_text())
    assert len(tasks)==120 and all(set(t)=={"id","train","test"} for t in tasks)
    for t in tasks:
        assert all(isinstance(g,list) and isinstance(g[0],list) for g in t["test"])
    out=[]
    for t in tasks:
        start=time.perf_counter();r=solve(t);out.append({"id":t["id"],**r,"elapsed":time.perf_counter()-start})
    print(json.dumps(out,separators=(",",":")))
