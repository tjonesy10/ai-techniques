"""Compare a predeclared sharded Dory replication with archived full-batch X310."""
import argparse,json,hashlib
from pathlib import Path
from tools.x271_model_probe import ROOT
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(out):
    r=json.loads((out/'merge-ready.json').read_text());assert r==dict(output_sha256=sha(out/'dory1-private.tsv'),receipt_sha256=sha(out/'dory1.receipt.json'),plan_sha256=sha(out/'shard-plan.json'))
    plan=json.loads((out/'shard-plan.json').read_text());assert plan['backend']=='dory1' and plan['kind']=='json' and plan['shard_size']==4 and len(plan['shards'])==6 and plan['rows']==24
    assert (out/'manifest.json').read_bytes()==(ROOT/'runs/X310-dev-001/manifest.json').read_bytes()
    a={r['uid']:r for r in map(json.loads,(ROOT/'runs/X310-dev-001/dory1-rows.jsonl').read_text().splitlines())}
    b={r['uid']:r for r in map(json.loads,(out/'dory1-rows.jsonl').read_text().splitlines())};assert set(a)==set(b) and len(a)==24
    rp=json.loads((out/'dory1.receipt.json').read_text());old=json.loads((ROOT/'runs/X310-dev-001/dory1-report.json').read_text())['process'];audit=json.loads((out/'dory1-audit.json').read_text());assert audit['rows']==24
    fields=('prompt_sha256','query_digest','schema_digest','input_tokens','generated_tokens','stop','raw_sha256','model_digest','valid','model_correct','mixed_digests','mixed_flags')
    rows=[];counts={k:0 for k in fields}
    for uid,x in a.items():
        row=dict(uid=uid,equal={k:x[k]==b[uid][k] for k in fields})
        for k,v in row['equal'].items():counts[k]+=v
        rows.append(row)
    gates=dict(all_inputs=all(counts[k]==24 for k in ('prompt_sha256','query_digest','schema_digest','input_tokens')),all_raw=all(counts[k]==24 for k in ('generated_tokens','stop','raw_sha256')),all_decisions=all(counts[k]==24 for k in ('model_digest','valid','model_correct','mixed_digests','mixed_flags')),all_shards=rp['shards']==6 and rp['attempts']>=6,known_total_cost=rp['failed_unknown_cost_attempts']==0 and rp['total_known_cpu_s']<=1.25*old['cpu_s'])
    result=dict(equal_counts=counts,old_process=old,sharded_process=rp,gates=gates,known_cpu_ratio=rp['total_known_cpu_s']/old['cpu_s'],audit=audit)
    (out/'comparison-report.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');(out/'comparison-rows.jsonl').write_text(''.join(json.dumps(x,sort_keys=True)+'\n' for x in rows));print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();check(a.output)
