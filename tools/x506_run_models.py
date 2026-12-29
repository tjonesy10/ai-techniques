"""Reproduce X506 per-arm process accounting; protect frozen input from output aliasing."""
import argparse,json,os,resource,subprocess,time
from pathlib import Path
def run(local,probe,weights,arm,depth,input_name):
    input_file=local/input_name;output=local/(arm+'.tsv');log=local/(arm+'.log')
    if input_file.resolve() in {output.resolve(),log.resolve()} or (output.exists() and os.path.samefile(input_file,output)):
        raise ValueError('input must not alias output')
    env=dict(PATH='/usr/bin:/bin:/usr/local/bin',HOME='/tmp/dory-isolated/home',TMPDIR='/tmp/dory-isolated/tmp',LANG='C.UTF-8')
    t=time.monotonic();rc=None;timed_out=False
    with input_file.open('rb') as f,output.open('wb') as out,log.open('wb') as err:
        try:rc=subprocess.run([str(probe),str(weights),str(depth)],stdin=f,stdout=out,stderr=err,env=env,timeout=600).returncode
        except subprocess.TimeoutExpired:timed_out=True
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    meta=dict(cpu_s=r.ru_utime+r.ru_stime,wall_s=time.monotonic()-t,peak_rss_kib=r.ru_maxrss,exit_code=rc,timeout=timed_out)
    (local/(arm+'.json')).write_text(json.dumps(meta,indent=2)+'\n');return meta
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('local',type=Path);p.add_argument('probe',type=Path);p.add_argument('weights',type=Path);p.add_argument('arm',choices=['dory1','dory2','direct']);p.add_argument('depth',type=int,choices=[1,2]);p.add_argument('input_name')
    a=p.parse_args();print(run(a.local,a.probe,a.weights,a.arm,a.depth,a.input_name))
