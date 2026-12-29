import subprocess,sys,resource,time,json
from pathlib import Path
loop,inp,out,limit=sys.argv[1:]
p=Path(out);st=time.monotonic()
env={'PATH':'/usr/bin:/bin:/usr/local/bin','HOME':'/tmp/dory-isolated/home','TMPDIR':'/tmp/dory-isolated/tmp','LANG':'C.UTF-8'}
with open(inp,'rb') as i,p.open('wb') as o,open(out+'.log','wb') as e:
    try:
        r=subprocess.run(['/tmp/dory-isolated/probe','/tmp/dory-isolated/dory.gguf',loop],stdin=i,stdout=o,stderr=e,env=env,timeout=int(limit))
        code=r.returncode
    except subprocess.TimeoutExpired:code=124
ru=resource.getrusage(resource.RUSAGE_CHILDREN)
s=dict(exit_code=code,cpu_s=ru.ru_utime+ru.ru_stime,wall_s=time.monotonic()-st,peak_rss_kib=ru.ru_maxrss)
Path(out+'.time.json').write_text(json.dumps(s)+'\n');print(s)
raise SystemExit(code)
