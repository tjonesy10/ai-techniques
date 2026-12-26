"""Census scoring against typed author reference and checkpoint attack controls."""
import collections,json,pathlib,sys,time,resource
from tools.x216_run import unpack,sha,blob
from tools.x215_audit import run as audit215

def main(ref,sequential,checkpoint,repeat,replay,out):
    t=time.perf_counter();reference=json.loads((ref/'expected.json').read_text())
    result={k:json.loads((p/'receipts.json').read_text()) for k,p in [('sequential',sequential),('checkpoint',checkpoint),('repeat',repeat),('replay',replay)]}
    assert all(len(r)==len(reference) for r in result.values())
    # Score candidate X215 receipts against author reference, exactly as X215.
    audit215(ref,checkpoint,repeat,out.with_name('policy-audit.json'))
    a=json.loads(out.with_name('policy-audit.json').read_text())
    comparison={k:sum(x==y for x,y in zip(r,reference)) for k,r in result.items()}
    timing={k:json.loads((p/'timing.json').read_text()) for k,p in [('sequential',sequential),('checkpoint',checkpoint),('repeat',repeat),('replay',replay)]}
    closures=collections.Counter(); closed=set();later=0;resolved_leaks=0;current=None
    rows=json.loads((ref/'visible.json').read_text())
    for row,r,actual in zip(rows,reference,result['checkpoint']):
        if row['seed']!=current:current=row['seed'];closed=set()
        if r.get('event',{}).get('kind')=='closure_confirmed':
            closures[r['event']['family']]+=1;closed.add(r['case'])
        if 'reports' in r:
            later+=len(closed);resolved_leaks+=len(set(actual['reports'])&closed)
    sample=json.loads((checkpoint/'sample.json').read_text());raw=sample['raw'].encode()
    seed,day,prefix,digest=(sample[x] for x in ('seed','day','prefix','digest'))
    unpack(raw,digest,seed,day,prefix)
    mutated=json.loads(raw);key=next(iter(mutated['cases']));mutated['cases'][key]['epoch']+=1
    probes=[(raw,'0'*64,seed,day,prefix),(raw,digest,seed+1,day,prefix),(raw,digest,seed,day+1,prefix),(raw,digest,seed,day,'0'*64),(blob(mutated),digest,seed,day,prefix),(b'{',sha(b'{'),seed,day,prefix)]
    rejected=0
    for args in probes:
        try:unpack(*args)
        except (ValueError,AssertionError,KeyError,TypeError):rejected+=1
    checkpoint_reduction=1-timing['checkpoint']['source_bytes']/timing['replay']['source_bytes']
    exact_policies=all(r==result['sequential'] for r in result.values())
    identical_bytes=all((p/'receipts.json').read_bytes()==(sequential/'receipts.json').read_bytes() for p in (checkpoint,repeat,replay))
    gates={'quality':a['gates']['action_report_quality'] and a['gates']['followup'] and a['gates']['report_census'] and exact_policies,'closure':all(closures[k]>=1 for k in ('supplier_onboarding','payment_cleanup','risk_audit')) and resolved_leaks==0,'source_replay_savings':checkpoint_reduction>=.8,'integrity':rejected==6 and a['controls_rejected']==6 and exact_policies and identical_bytes}
    obj={'gates':gates,'gate_pass':all(gates.values()),'reference_receipt_count':len(reference),'exact_receipts':comparison,'closures':dict(closures),'later_closed_case_cutoffs':later,'resolved_report_leaks':resolved_leaks,'checkpoint_controls_rejected':rejected,'receipt_controls_rejected':a['controls_rejected'],'checkpoint_source_reduction':checkpoint_reduction,'policies_semantically_exact':exact_policies,'all_policy_bytes_exact':identical_bytes,'timing':timing,'policy_counts':a['counts'],'audit_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    out.write_text(json.dumps(obj,indent=2)+'\n');print(json.dumps(obj,indent=2))
if __name__=='__main__':main(*map(pathlib.Path,sys.argv[1:]))
