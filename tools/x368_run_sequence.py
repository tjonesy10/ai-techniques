"""Sequential fresh-instance arms, including total child CPU and RSS."""
import argparse,json,os,resource,subprocess,sys,time
from pathlib import Path
from tools.x368_cold_routing import ORDER,BACKENDS,dirname,js,prepare,read,DEST

def timed(path,args):
    # Each timings wrapper is a separate process, so RUSAGE_CHILDREN is per command.
    subprocess.run([sys.executable,__file__,"--measure",str(path),"--",*args],check=True)

def main():
    if sys.argv[1:2]==["--measure"]:
        p=Path(sys.argv[2]);start=time.monotonic()
        ret=subprocess.run(sys.argv[4:]).returncode
        r=resource.getrusage(resource.RUSAGE_CHILDREN)
        p.write_text(js(dict(wall_s=time.monotonic()-start,cpu_s=r.ru_utime+r.ru_stime,peak_rss_kib=r.ru_maxrss,exit=ret)))
        raise SystemExit(ret)
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--workspace",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    assert prepare(a.source)[0]==read(DEST/"manifest.json")
    bins=a.output/"bins";bins.mkdir()
    base=[sys.executable,"-m","tools.x368_cold_routing","--workspace",str(a.workspace)]
    for b in BACKENDS:
        timed(bins/(b+".prep.json"),base+["--output",str(bins),"--backend",b,"--prep"])
    for m,k,b in ORDER:
        dest=a.output/dirname(m,k,b);dest.mkdir()
        print(dest.name,flush=True)
        timed(dest/"outer.json",base+["--source",str(a.source),"--binpath",str(bins),"--output",str(dest),"--mix",m,"--arm",k]+(["--backend",b] if b else []))
    subprocess.run([sys.executable,"-m","tools.x368_cold_audit","--source",str(a.source),"--output",str(a.output)],check=True)
if __name__=="__main__":main()
