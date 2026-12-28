"""Independent active-spec enumeration and receipt check for Lean and Rust."""
import itertools,json,subprocess,sys,time
from pathlib import Path

def main(lean,exe):
    w,c=time.perf_counter(),time.process_time();seen=set();counts={}
    rows=Path(lean).read_text().splitlines();assert len(rows)==1536
    all_specs={f"{s}:{m}" for s in ("?","north","south") for m in ("units","amount","count")}
    inputs=[];expected=[]
    for row in rows:
        src,specs,*reported=row.split("\t")
        items=specs.split(",") if specs else []
        key=(src,frozenset(items))
        assert src in ("?","1","2") and len(items)==len(set(items)) and set(items)<=all_specs and key not in seen
        seen.add(key)
        if len(items)!=1: result="hold\tconflict"
        else:
            scope,metric=items[0].split(":")
            if scope=="?": result="hold\tmissing_scope"
            elif src=="?":result="hold\tmissing_source"
            else:result=f"act\t{scope}\t{metric}\t{src}"
        assert "\t".join(reported)==result
        counts[result.split("\t")[0]] = counts.get(result.split("\t")[0],0)+1
        inputs.append(src+"\t"+specs);expected.append(result)
    assert len(seen)==3*2**len(all_specs)
    def run(lines):
        return subprocess.run([exe],input="\n".join(lines)+"\n",capture_output=True,text=True,timeout=30)
    p=run(inputs);assert p.returncode==0 and p.stdout.splitlines()==expected
    corruptions=0
    for bad in ["0\tnorth:units","-1\tnorth:units","18446744073709551616\tnorth:units","1\twest:units","1\tnorth:other","1\tnorth:units,north:units","no-tab"]:
        p=run([bad]);assert p.returncode!=0 and not p.stdout;corruptions+=1
    print(json.dumps(dict(cases=len(rows),counts=counts,invalids_rejected=corruptions,cpu_s=time.process_time()-c,wall_s=time.perf_counter()-w)))
if __name__=="__main__":main(*sys.argv[1:])
