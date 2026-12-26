"""Compare actual Inkling output with matched frozen Dory readouts; no new Dory inference."""
import argparse,json,hashlib,collections
from pathlib import Path
from tools.x309_bfcl_candidates import digest,load_questions
from tools.x309_bfcl_score import PIN,matches
from tools.x310_bfcl_model_score import proposal
from tools.x310_bfcl_model_audit import scan,compatible
from tools.x271_model_probe import ROOT
MODES=('dory','inkling','union','dory_if_valid_else_inkling','agreement')
def collect(out,backend):
    return {r.split('\t')[0]:r.split('\t')[1:] for r in (out/(backend+'-private.tsv')).read_text().splitlines()[1:]}
def test(src,dory,inkling):
    manifest=json.loads((inkling/'manifest.json').read_text())
    assert (inkling/'manifest.json').read_bytes()==(dory/'manifest.json').read_bytes()==(ROOT/'runs/X310-dev-001/manifest.json').read_bytes()
    darch={r['uid']:r for r in map(json.loads,(ROOT/'runs/X310-dev-001/dory1-rows.jsonl').read_text().splitlines())}
    ir={r['uid']:r for r in map(json.loads,(inkling/'inkling3-rows.jsonl').read_text().splitlines())}
    d=collect(dory,'dory1');i=collect(inkling,'inkling3')
    baselines={r['uid']:r for r in map(json.loads,(dory/'baseline-private.jsonl').read_text().splitlines())}
    totals={m:collections.Counter() for m in MODES};cost=collections.Counter();rows=[];checks=0
    for split,sha in PIN.items():
        path=src/'possible_answer'/f'BFCL_v3_{split}.json';assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
        gt={r['id']:r['ground_truth'] for r in map(json.loads,path.read_text().splitlines())};cases={k:(q,f) for k,q,f in load_questions(src,split)[0]}
        for r in [r for r in manifest if r['split']==split]:
            uid=r['uid'];q,f=cases[r['id']];props=f['parameters']['properties'];answers=gt[r['id']][0][f['name']]
            db,ib=bytes.fromhex(d[uid][1]),bytes.fromhex(i[uid][1]);dp,ip=proposal(db,props),proposal(ib,props)
            assert scan(db,props)==dp and scan(ib,props)==ip
            assert darch[uid]['raw_sha256']==hashlib.sha256(db).hexdigest() and ir[uid]['raw_sha256']==hashlib.sha256(ib).hexdigest()
            assert darch[uid]['model_digest']==(digest(dp) if dp else None) and ir[uid]['model_digest']==(digest(ip) if ip else None)
            b=baselines[uid]['baseline'];dc,ic=darch[uid]['cpu_s'],ir[uid]['cpu_s'];bc=baselines[uid]['baseline_cpu_s']
            def fuse(*xs):
                vals=[];seen=set()
                for v in list(xs)+b:
                    if v is not None and digest(v) not in seen:seen.add(digest(v));vals.append(v)
                return vals[:8]
            policies=dict(dory=fuse(dp),inkling=fuse(ip),union=fuse(dp,ip),dory_if_valid_else_inkling=fuse(dp if dp is not None else ip),agreement=fuse(dp if dp is not None and dp==ip else None))
            per=dict(dory=bc+dc,inkling=bc+ic,union=bc+dc+ic,dory_if_valid_else_inkling=bc+dc+(ic if dp is None else 0),agreement=bc+dc+ic)
            row=dict(uid=uid,split=split,id=r['id'],dory_digest=digest(dp) if dp else None,inkling_digest=digest(ip) if ip else None,policies={})
            for mode,calls in policies.items():
                flags=[]
                for a in calls:
                    x=set(a)==set(props) and all(matches(a[k],answers[k],props[k]['type']) for k in props)
                    y=set(a)==set(props) and all(any(compatible(a[k],v,props[k]['type']) for v in answers[k]) for k in props)
                    assert x==y;flags.append(x);checks+=1
                totals[mode].update(dict(n=1,top1=int(bool(flags) and flags[0]),top8=int(any(flags))))
                totals[mode][split+'_top8']+=any(flags);cost[mode]+=per[mode]
                row['policies'][mode]=dict(digests=[digest(x) for x in calls],flags=flags,cpu_s=per[mode])
            assert row['policies']['dory']['flags']==darch[uid]['mixed_flags'] and row['policies']['inkling']['flags']==ir[uid]['mixed_flags']
            rows.append(row)
    assert len(rows)==24
    policies={m:dict(totals=dict(totals[m]),cpu_s=cost[m],cpu_per_correct=cost[m]/totals[m]['top8'] if totals[m]['top8'] else None) for m in MODES}
    base=policies['dory'];gates={}
    for mode in ('inkling','union','dory_if_valid_else_inkling','agreement'):
        a=policies[mode];gates[mode]=dict(increase=a['totals']['top8']>=base['totals']['top8']+(0 if mode=='inkling' else 2),no_live_loss=a['totals']['live_simple_top8']>=base['totals']['live_simple_top8'],cpu_limit=a['cpu_per_correct'] is not None and a['cpu_per_correct']<=base['cpu_per_correct']*(1 if mode=='inkling' else 1.5))
    result=dict(policies=policies,gates=gates,verified_rows=24,verified_call_checks=checks)
    (inkling/'comparison-report.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    (inkling/'comparison-rows.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows));print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--dory',type=Path,required=True);p.add_argument('--inkling',type=Path,required=True);a=p.parse_args();test(a.source,a.dory,a.inkling)
