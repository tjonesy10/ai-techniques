"""Scalar per-row AdamW replay and all-array dense-equivalence verification."""
import argparse, hashlib, json, pathlib, math
import numpy as np
from . import x180_run as run
NAMES=('p','m','v','pre','post','losses')
def check(stats,arr):
    assert run.digest(*(arr[n] for n in NAMES))==stats['arrays_sha256']
    assert all(np.isfinite(arr[n]).all() for n in NAMES)
    assert arr['p'].shape==arr['m'].shape and arr['v'].shape==(arr['p'].shape[0],)
    assert arr['pre'].shape==arr['post'].shape and arr['losses'].shape==(run.STEPS,)
def scalar(p0,ids,targets,rows,arr,arm):
    mx=0.;lr=.003;decay=1-lr*.01
    for i in rows:
        p=p0[i].copy();m=np.zeros(run.WIDTH,dtype=np.float64);v=0.
        for t in range(1,run.STEPS+1):
            positions=np.flatnonzero(ids[t-1]==i);touch=len(positions)>0
            if arm=='skip' and not touch:continue
            if touch:
                j=int(positions[0]);mx=max(mx,float(np.max(np.abs(p-arr['pre'][t-1,j]))));g=p-targets[t-1,j]
            else:g=np.zeros(run.WIDTH,dtype=np.float64)
            m=.9*m+.1*g;v=.999*v+.001*float(np.dot(g,g)/run.WIDTH)
            p=decay*p-lr*(m/(1-.9**t))/(math.sqrt(v/(1-.999**t))+1e-8)
            if touch:mx=max(mx,float(np.max(np.abs(p-arr['post'][t-1,j]))))
        mx=max(mx,float(np.max(np.abs(p-arr['p'][i]))),float(np.max(np.abs(m-arr['m'][i]))),abs(v-arr['v'][i]))
    return mx
def main():
    p=argparse.ArgumentParser();p.add_argument('first',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args()
    ts=[json.loads((p/'timing.json').read_text()) for p in (a.first,a.repeat)]
    maps=[{(r['stratum'],r['seed'],r['arm']):r for r in t['rows']} for t in ts];assert set(maps[0])==set(maps[1])=={(s,seed,arm) for s in run.STRATA for seed in run.SEEDS for arm in run.ARMS}
    res=[];rejected=0;checks=0
    for s in run.STRATA:
        for seed in run.SEEDS:
            p0,ids,target=run.inputs(s,seed);seen=np.unique(ids);sample=sorted(ids[0])[:8]+[i for i in range(len(p0)) if i not in set(ids[0])][:8]
            row=dict(stratum=s,seed=seed,arms={},touched_rows=len(seen))
            for repeat,folder in enumerate((a.first,a.repeat)):
                dense=np.load(folder/f'{s}-{seed}-dense.npz')
                for arm in run.ARMS:
                    stats=maps[repeat][s,seed,arm];other=maps[1-repeat][s,seed,arm];assert stats['arrays_sha256']==other['arrays_sha256'] and stats['trace_sha256']==run.digest(p0,ids,target)
                    arr=np.load(folder/f'{s}-{seed}-{arm}.npz');check(stats,arr)
                    expected=len(p0) if arm=='dense' else len(seen)
                    assert stats['allocated_rows']==expected and stats['payload_bytes']==expected*(264 if arm=='dense' else 272)+8
                    errors={k:float(np.max(np.abs(arr[k]-dense[k]))) for k in NAMES}
                    if repeat==0:
                        sm=scalar(p0,ids,target,sample,arr,arm);assert sm<=1e-9;checks+=len(sample)*run.STEPS
                    else:sm=None
                    if not rejected:
                        for i,key in enumerate(NAMES):
                            corrupted={n:arr[n] for n in NAMES};corrupted[key]=corrupted[key].copy();corrupted[key].flat[0]+=1
                            try:check(stats,corrupted)
                            except AssertionError:rejected+=1
                            else:raise AssertionError('corruption accepted')
                    row['arms'].setdefault(arm,[]).append(dict(errors=errors,scalar_max_error=sm,stats=stats))
                    arr.close()
                dense.close()
            res.append(row)
    assert rejected==6
    gates=[]
    for r in res:
        for j in range(2):
            d=r['arms']['dense'][j]['stats'];v=r['arms']['lazy'][j];l=v['stats']
            gates.append(dict(stratum=r['stratum'],seed=r['seed'],repeat=j,correct=max(v['errors'][k] for k in ('p','m','v','pre','post'))<=1e-9,payload_gain=1-l['payload_bytes']/d['payload_bytes'],time_ratio=l['active_s']/d['active_s'],overhead_ratio=l['approx_state_bytes']/d['approx_state_bytes'],resource_pass=l['payload_bytes']<=.75*d['payload_bytes'] and l['active_s']<=1.05*d['active_s'],python_overhead_pass=l['approx_state_bytes']<=d['approx_state_bytes']))
    result=dict(rows=res,gates=gates,corruptions_rejected=rejected,scalar_step_checks=checks,repeat_semantic_exact=True,first_total_s=ts[0]['total_s'],repeat_total_s=ts[1]['total_s'],peak_rss_kib=[t['peak_rss_kib'] for t in ts])
    a.out.write_text(json.dumps(result,indent=2)+'\n');print('correct',sum(g['correct'] for g in gates),'/',len(gates),'resource',sum(g['resource_pass'] for g in gates),'python',sum(g['python_overhead_pass'] for g in gates),'max error',max(max(a['errors'][n] for n in ('p','m','v','pre','post')) for row in res for a in row['arms']['lazy']))
if __name__=='__main__':main()
