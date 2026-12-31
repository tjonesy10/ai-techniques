"""Reuse the frozen X561 workload with a separate acquisition adapter."""
import argparse
import json
from pathlib import Path
from runtime import cldr_blob_report as rt
from tools import x561_cldr_report as harness


def main():
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--reverse",action="store_true")
    p.add_argument("--child",nargs=2)
    a=p.parse_args()
    harness.rt=rt
    harness.__name_or_module__="tools.x562_cldr_report"
    if a.child:
        v, phase=a.child
        rt.publish(a.output,rt.acquire(int(v),*harness.load(a.root,int(v))),phase)
        return
    harness.run(a.root,a.output,a.reverse)
    controls=[]
    for v in rt.PINS:
        m,ra,rb=harness.load(a.root,v)
        for w in rt.PINS:
            if v==w: continue
            _,wa,wb=harness.load(a.root,w)
            for role,x,y in (("region",wa,rb),("names",ra,wb)):
                try:
                    rt.acquire(v,dict(m,region=rt.sha(x),names=rt.sha(y)),x,y)
                except ValueError:
                    controls.append([v,w,role,True])
                else:
                    controls.append([v,w,role,False])
    a.output.with_suffix(".controls.json").write_text(json.dumps(controls))


if __name__=="__main__":
    main()
