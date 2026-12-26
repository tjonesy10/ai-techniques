"""Redact hidden target markers before the policy worker sees the data."""
import argparse,hashlib,json,pathlib,resource,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
def blob(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for k in ('source','policy','output'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();start=time.perf_counter();pin=json.loads((ROOT/'runs/X212-dev-001/source-manifest.json').read_text())
    for fn,h in pin['hashes'].items():assert sha((a.source/fn).read_bytes())==h
    assert sha(a.policy.read_bytes())==pin['policy_sha256']
    tapes={};n=0
    for seed,count in sorted(pin['counts'].items()):
        rows=[json.loads(l) for l in (a.source/f'tapes/seed-{seed}.jsonl').read_text().splitlines()];assert len(rows)==count
        vis=[]
        for r in rows:
            if r['event_class']=='report_cutoff':vis.append(dict(kind='cutoff',day=r['day']))
            elif r['event_class'] in ('email','user'):
                vis.append(dict(kind='observation',day=r['day'],case=r['obligation_id'],id=r['event_id'],event=r['payload']['event']))
                n+=1
        tapes[seed]=vis
    a.output.mkdir(parents=True,exist_ok=True);raw=blob(tapes);(a.output/'visible.json').write_bytes(raw)
    (a.output/'prepare.json').write_text(json.dumps(dict(visible_sha256=sha(raw),observations=n,cutoffs=sum(v['kind']=='cutoff' for rows in tapes.values() for v in rows),wall_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2)+'\n')
if __name__=='__main__':main()
