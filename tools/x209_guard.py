"""Guard the registered weight-only build against time and resident-memory caps."""
import json,pathlib,subprocess,sys,time

def peak_sample(peak,lines):
    return max([peak]+[int(s.split()[1]) for s in lines if s.startswith(('VmHWM:','VmRSS:'))])

def main():
    assert len(sys.argv)==4
    output=pathlib.Path(sys.argv[-1]);output.mkdir(parents=True,exist_ok=True)
    start=time.monotonic();peak=0;reason=None
    with (output/'build.log').open('wb') as log:
        p=subprocess.Popen([sys.executable,'-m','tools.x209_build',*sys.argv[1:]],stdout=log,stderr=subprocess.STDOUT)
        while p.poll() is None:
            try:
                lines=pathlib.Path(f'/proc/{p.pid}/status').read_text().splitlines()
                peak=peak_sample(peak,lines)
            except (FileNotFoundError,ProcessLookupError):pass
            if time.monotonic()-start>=300:reason='time_cap'
            if peak>=4*1024**2:reason='rss_cap'
            if reason:
                p.kill();break
            time.sleep(.1)
        code=p.wait()
    if code or reason:
        result=dict(status='failed',reason=reason or 'builder_nonzero',exit_code=code,total_s=time.monotonic()-start,observed_peak_rss_kib=peak)
        (output/'failure.json').write_text(json.dumps(result,indent=2)+'\n')
        print(result,flush=True);raise SystemExit(1)
    assert (output/'build.json').exists()
    print(json.loads((output/'build.json').read_text()),flush=True)
if __name__=='__main__':main()
