import subprocess,resource,time,json,sys
from pathlib import Path
name,cap,*cmd=sys.argv[1:]
t=time.perf_counter();r=subprocess.run(cmd,timeout=int(cap))
u=resource.getrusage(resource.RUSAGE_CHILDREN);z=dict(wall=time.perf_counter()-t,user=u.ru_utime,system=u.ru_stime,peak_rss_kib=u.ru_maxrss,exit=r.returncode)
Path(name+'.time').write_text(json.dumps(z));print(z)
raise SystemExit(r.returncode)
