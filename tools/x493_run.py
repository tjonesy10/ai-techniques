"""Bounded actual extraction, no model generation or external tool calls."""
import hashlib,json,os,resource,subprocess,sys,time
from pathlib import Path
MODEL=Path('/tmp/dory-isolated/dory.gguf')
PROBE=Path('/tmp/dory-isolated/embedding-probe')
EXPECTED='ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c'
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while (b:=f.read(1024*1024)):h.update(b)
    return h.hexdigest()
def main():
    depth=int(sys.argv[1]);tmp=Path(sys.argv[2]);out=Path(sys.argv[3]);assert depth in (1,2)
    assert digest(MODEL)==EXPECTED
    env={'PATH':'/usr/bin:/bin:/usr/local/bin','HOME':'/tmp/dory-isolated/home','TMPDIR':'/tmp/dory-isolated/tmp','LANG':'C.UTF-8'}
    raw=tmp/f'depth{depth}.tsv'; before=resource.getrusage(resource.RUSAGE_CHILDREN);t=time.monotonic();rc=None
    with (tmp/'inputs.tsv').open('rb') as i,raw.open('wb') as o,(tmp/f'depth{depth}.log').open('wb') as err:
        try:rc=subprocess.run([str(PROBE),str(MODEL),str(depth)],stdin=i,stdout=o,stderr=err,env=env,timeout=720).returncode
        except subprocess.TimeoutExpired:rc=124
    after=resource.getrusage(resource.RUSAGE_CHILDREN)
    result={'depth':depth,'exit_code':rc,'cpu_s':after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime,'wall_s':time.monotonic()-t,'peak_rss_kib':after.ru_maxrss,'raw_sha256':digest(raw),'output_lines':sum(1 for _ in raw.open('rb')),'checkpoint_sha256':EXPECTED}
    (out/f'depth{depth}.timing.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
if __name__=='__main__':main()
