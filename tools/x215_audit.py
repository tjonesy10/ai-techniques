"""Full-census scoring by exact receipt comparison with independent reference."""
import collections,copy,hashlib,json,pathlib,sys,time,resource
from tools.x212_run import observe,decide

def exact(got,want):
    return isinstance(got,list) and len(got)==len(want) and all(g==w for g,w in zip(got,want))

def run(ref,first,repeat,out):
    t=time.perf_counter();resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));resource.setrlimit(resource.RLIMIT_CPU,(120,120))
    raw=(first/'receipts.json').read_bytes();p=json.loads(raw);q=json.loads((repeat/'receipts.json').read_bytes())
    v=json.loads((ref/'visible.json').read_text());target=json.loads((ref/'expected.json').read_text())
    assert len(v)==len(target)==len(p)==len(q)
    c=collections.Counter();strata=collections.defaultdict(collections.Counter);report_strata=collections.defaultdict(collections.Counter);misses=[];known={};states={};seed=None
    def bin_count(key,correct):strata[key]['total']+=1;strata[key]['exact']+=int(correct)
    for i,(row,x,y) in enumerate(zip(v,p,target)):
        if seed!=row['seed']:seed=row['seed'];known={};states={}
        if row['class']!='report_cutoff':
            assert set(y)=={'case','event','action','file','error'} and y['event']
            e=y['event'];known[y['case']]=e['family'];c['observations']+=1
            state=states.setdefault(y['case'],dict(paused=False,closed=False,family=None,facts={}))
            observe(state,{'day':row['day'],'id':str(i),'event':e})
            correct=x==y;c['exact_event_receipts']+=correct
            bin_count(e['family']+'/'+e['kind'],correct)
            c['reference_actions']+=y['action'] is not None
            c['candidate_actions']+=x.get('action') is not None
            c['action_exact']+=x.get('action')==y['action'] and x.get('case')==y['case'] and x.get('event')==y['event'] and x.get('error')==y['error'] and x.get('file')==y['file']
            c['correct_nonnull_actions']+=correct and y['action'] is not None
            c['correct_silence']+=correct and y['action'] is None
            c['empty_baseline_exact_actions']+=y['action'] is None
            c['reference_review_attachments']+=y['file'] is not None
            c['correct_attachment_receipts']+=y['file'] is not None and y['file']==x.get('file') and correct
            if x.get('action') is not None:
                c['extra_actions']+=y['action'] is None
                c['wrong_case_or_epoch']+=x.get('case')!=y['case'] or y['action'] is None or x['action'].get('epoch')!=y['action']['epoch']
            if not correct:misses.append({'position':i,'candidate':x,'reference':y})
            continue
        c['cutoffs']+=1
        fx=x['followups'];fy=y['followups'];rx=x['reports'];ry=y['reports']
        c['followup_exact']+=sum(fx.get(k)==a for k,a in fy.items())
        c['followup_required']+=len(fy);c['followup_extra']+=len(set(fx)-set(fy));c['followup_wrong_fields']+=sum(k in fx and fx[k]!=a for k,a in fy.items())
        for k,a in fx.items():
            c['wrong_case_or_epoch']+=k not in fy or a.get('epoch')!=fy[k]['epoch']
        base={k for k,s in states.items() if decide(seed,row['day'],k,s)['policy']}
        c['x212_typed_due_true']+=len(base&set(fy));c['x212_typed_due_extra']+=len(base-set(fy));c['x212_typed_due_missed']+=len(set(fy)-base)
        c['report_expected_rows']+=len(ry);c['report_candidate_rows']+=len(rx);c['report_missing_rows']+=len(set(ry)-set(rx));c['report_extra_rows']+=len(set(rx)-set(ry))
        c['exact_cutoffs']+=x==y
        for k,r in ry.items():
            correct=rx.get(k)==r;c['report_exact_rows']+=correct
            narrow=copy.deepcopy(r);narrow['outstanding']=narrow['outstanding'][:1]
            c['first_item_oracle_baseline_exact_rows']+=narrow==r
            c['outstanding_items']+=len(r['outstanding'])
            c['paused_report_rows']+=r['paused'];c['overdue_rows']+=r['overdue']
            c['stale_payment_rows']+=any(a[1]=='verification_stale' for a in r['outstanding'])
            c['open_finding_rows']+=any(a[1]=='finding_open' for a in r['outstanding'])
            f=known[k];st=f+'/'+r['stage'];report_strata[st]['total']+=1;report_strata[st]['exact']+=correct
        if x!=y:misses.append({'position':i,'candidate':x,'reference':y})
    # Hold the proposed baseline receipts to exact equality. Six different deliberate corruptions.
    ai=next(i for i,y in enumerate(target) if y.get('action') is not None)
    ri=next(i for i,y in enumerate(target) if y.get('reports'))
    fi=next(i for i,y in enumerate(target) if y.get('followups'))
    ki=next(iter(target[ri]['reports']));ck=next(iter(target[fi]['followups']))
    controls=[]
    for field,value in [('case','OBL-FAKE'),('action',None)]:
        bad=copy.deepcopy(target);bad[ai][field]=value;controls.append(not exact(bad,target))
    bad=copy.deepcopy(target);bad[ai]['action']['epoch']+=1;controls.append(not exact(bad,target))
    bad=copy.deepcopy(target);del bad[ri]['reports'][ki];controls.append(not exact(bad,target))
    bad=copy.deepcopy(target);bad[ri]['reports'][ki]['waiting_on']=['not-a-party'];controls.append(not exact(bad,target))
    bad=copy.deepcopy(target);bad[fi]['followups']['OBL-FAKE']=bad[fi]['followups'][ck];controls.append(not exact(bad,target))
    repeat_exact=raw==(repeat/'receipts.json').read_bytes()
    action_ratio=c['action_exact']/c['observations'];report_ratio=c['report_exact_rows']/max(1,c['report_expected_rows']+c['report_extra_rows'])
    gates={'action_report_quality':action_ratio>=.99 and report_ratio>=.99 and c['wrong_case_or_epoch']==0,
           'followup':c['followup_exact']==c['followup_required'] and c['followup_extra']==0 and c['followup_wrong_fields']==0,
           'report_census':c['report_missing_rows']==c['report_extra_rows']==0,
           'audit':all(controls) and repeat_exact}
    obj={'gates':gates,'gate_pass':all(gates.values()),'counts':dict(c),'action_exact_rate':action_ratio,'report_exact_rate':report_ratio,'event_strata':{k:dict(v) for k,v in sorted(strata.items())},'report_strata':{k:dict(v) for k,v in sorted(report_strata.items())},'controls_rejected':sum(controls),'repeat_exact':repeat_exact,'receipt_sha256':hashlib.sha256(raw).hexdigest(),'miss_count':len(misses),'audit_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    out.write_text(json.dumps(obj,indent=2)+'\n')
    out.with_name('misses.json').write_text(json.dumps(misses,indent=2)+'\n')
    print(json.dumps({k:v for k,v in obj.items() if k not in ('event_strata','report_strata')},indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
