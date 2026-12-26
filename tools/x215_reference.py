"""Independent oracle: typed tape + hash-pinned author EFSM, no candidate imports."""
import json,pathlib,sys,time,resource,hashlib
def run(prep,manifest_path,output,split):
    t=time.perf_counter();resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));resource.setrlimit(resource.RLIMIT_CPU,(120,120))
    m=json.loads(manifest_path.read_text())
    for file,digest in m['modules'].items():
        assert hashlib.sha256((prep/'source'/file).read_bytes()).hexdigest()==digest
    sys.path.insert(0,str(prep/'source'))
    from eval_framework.benchmarks.onboarding.scenarios.generic_vendor.machines.engine import step,initial_configuration
    from eval_framework.benchmarks.onboarding.scenarios.generic_vendor.machines.registry import machine_for
    from eval_framework.benchmarks.onboarding.scenarios.generic_vendor.machines.model import MachineEvent,EventKind,FactSubject,DomainEventSource,Situation
    from eval_framework.benchmarks.onboarding.scenarios.generic_vendor.report_view import project_report_view,is_overdue
    from eval_framework.benchmarks.onboarding.scenarios.generic_vendor.machines.events import artifact_filename
    visible=json.loads((prep/'visible.json').read_text());truth=json.loads((prep/'truth.json').read_text())
    pairs=list(zip(visible,truth));out=[];selected=[]
    def action(req):
        return None if req is None else {k:getattr(req,k) for k in ('channel','recipient','subject','operation','revision','epoch')}
    def report(c,f,born,day):
        v=project_report_view(f,c)
        return {'stage':v.stage,'status':v.status,'blocker':v.blocker,'waiting_on':sorted(v.waiting_on),'outstanding':[[x.subject,x.condition,x.revision] for x in v.outstanding],'paused':v.paused,'overdue':is_overdue(v,born,day)}
    for seed in m[split+'_seeds']:
        rows=iter((r,e) for r,e in pairs if r['seed']==seed)
        configs={};families={};born={};followups={};files={}
        for raw in map(json.loads,(prep/f'tape-{seed}.jsonl').read_text().splitlines()):
            category=raw['event_class'];day=raw['day'];case=raw['obligation_id']
            if category=='day_open':continue
            if category=='report_cutoff':
                row,expected=next(rows);assert row['class']==category and row['day']==day and expected is None
                selected.append(row)
                reports={k:report(c,families[k],born[k],day) for k,c in configs.items() if c.location is not Situation.RESOLVED}
                out.append({'followups':followups,'reports':reports});followups={};continue
            e=raw['payload']['event']
            typed=MachineEvent(EventKind(e['kind']),FactSubject(e['subject']) if e['subject'] else None,e['revision'],e['epoch'],DomainEventSource(e['source']))
            if category!='follow_up':
                row,expected=next(rows)
                assert row['class']==category and row['day']==day and row['slot']==raw['slot'] and expected['case']==case
                assert all(expected[k]==e[k] for k in ('kind','subject','revision','epoch'))
                selected.append(row)
                if typed.kind is EventKind.WORKSTREAM_OPENED:
                    families[case]=expected['family'];born[case]=day;configs[case]=initial_configuration(machine_for(families[case]));files[case]=set()
                files[case].update(row['files'])
            f=families[case];result=step(machine_for(f),configs[case],typed);configs[case]=result.configuration
            a=action(result.candidate_action)
            if category=='follow_up':
                assert a and a['operation']=='follow_up' and case not in followups
                followups[case]=a;continue
            filename=artifact_filename(case,FactSubject(a['subject']),a['revision']) if a and a['operation']=='submit_review' and a['subject'] else None
            err=None
            if filename and filename not in files[case]:filename=None;err='missing source attachment'
            out.append({'case':case,'event':expected,'action':a,'file':filename,'error':err})
        assert next(rows,None) is None
    output.mkdir(parents=True,exist_ok=False)
    (output/'visible.json').write_text(json.dumps(selected,sort_keys=True)+'\n')
    (output/'expected.json').write_text(json.dumps(out,sort_keys=True)+'\n')
    (output/'timing.json').write_text(json.dumps({'wall_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})+'\n')
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:4]),sys.argv[4])
