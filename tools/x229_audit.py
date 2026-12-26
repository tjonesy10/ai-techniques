"""Fresh-source full census, checking actual durable rows against independent truth."""
import collections,copy,json,pathlib,sqlite3,sys
from tools.x218_prepare import blob,sha
from tools.x225_audit import reconstruct
from tools.x224_audit import verify
from tools.x227_audit import ack_check

def read(p):return json.loads(p.read_bytes())
def run(ref,prep,text,root,out):
    truth=read(ref/'expected.json');rows=read(ref/'visible.json');inputs=read(prep/'visible.json');labels=read(prep/'labels.json')
    expected=reconstruct(ref,prep);items={it['id']:it for it in inputs if it['envelope'] is not None}
    count=len(inputs); selected=read(prep/'selection.json');S=len(selected)
    assert len(items)==len(labels)==sum(x['class']!='report_cutoff' for x in rows)+5*S
    receipts=read(text/'receipts.json');exact_text=receipts==truth
    counts=collections.Counter();strata=collections.Counter()
    for row,a in zip(rows,truth,strict=True):
        if row['class']=='report_cutoff':
            counts['cutoffs']+=1;counts['reports']+=len(a['reports']);counts['followups']+=len(a['followups'])
            counts['paused_report_rows']+=sum(v['paused'] for v in a['reports'].values())
        else:
            counts['observations']+=1;counts['actions']+=a['action'] is not None;counts['closures']+=a['event']['kind']=='closure_confirmed';counts['attachments']+=a['file'] is not None
            strata[a['event']['family']+'/'+a['event']['kind']]+=1
    checks={};timing={};all_acks=None
    for name,k in [('clean-1',1),('clean-8',8),('crash-8',8)]:
        p=root/name;can=read(p/'receipts.json');acc=read(p/'acceptance.json');actual={a:read(p/(a+'.json')) for a in expected}
        assert len(acc)==len(items) and {x['id'] for x in acc}==set(items)==set(labels)
        dispositions=collections.Counter(labels[x['id']]['variant']+'/'+x['status'] for x in acc)
        valid=all(verify(x,items[x['id']],labels[x['id']]) for x in acc)
        c=sqlite3.connect(p/'state.sqlite')
        dbcan=[json.loads(x[0]) for x in c.execute('SELECT payload FROM canonical ORDER BY position')]
        dbacc=[json.loads(x[0]) for x in c.execute('SELECT payload FROM acceptance ORDER BY input_index')]
        dbstate=[{'seed':s,'case':case,'payload':json.loads(b),'digest':d,'predecessor':r} for s,case,b,d,r in c.execute('SELECT * FROM state ORDER BY seed,case_id')]
        dbnonce=[list(x) for x in c.execute('SELECT * FROM nonce ORDER BY seed,nonce')]
        dbout=[{'id':i,'payload':json.loads(b)} for i,b in c.execute('SELECT intent_id,payload FROM outbox ORDER BY intent_id')]
        dbok=(dbcan==truth and dbacc==acc and dbstate==expected['states'] and dbnonce==expected['nonces'] and dbout==expected['outbox'] and c.execute('SELECT source,cursor FROM meta').fetchone()==(sha((prep/'visible.json').read_bytes()),count));c.close()
        cuts=read(p/'crashes.json');acks=[json.loads(l) for l in (p/'ack-trace.jsonl').read_bytes().splitlines()]
        cutok=(len(cuts)==24 and len({(x['stratum'],x['stage']) for x in cuts})==24 and len({x['input_index'] for x in cuts})==24) if name=='crash-8' else not cuts
        last=0;replayed=0
        for x in cuts:
            i=x['input_index'];stage=x['stage'];cursor=x['observed_cursor'];want=i+1 if stage==3 else last+(i-last)//k*k
            cutok &= x['resume_cursor']==last and x['exit_code']==93 and cursor==want==x['expected_cursor'] and (x['ack_at_exit']<cursor if stage==3 else x['ack_at_exit']==cursor) and 0<=i+1-cursor<=k
            last=cursor;replayed+=i+1-cursor
        t=read(p/'timing.json');timing[name]=t
        check={'canonical_exact':can==truth,'acceptance':valid and sum(dispositions[v+'/reject'] for v in ('wrong_role','stale','mention','tamper'))==4*S and dispositions['duplicate/duplicate']==S,'durable_table_exact':actual==expected and dbok,'crash_ack':bool(cutok and ack_check(acks,k,count,cuts) and t['replayed_inputs']==replayed and t['attempts']==count+replayed)}
        checks[name]=check
        if name=='crash-8':all_acks=acks;test_cuts=cuts
    controls=[]
    for key,value in [('start',1),('end',1000),('kind','premature'),('durable_cursor',-1)]:
        bad=copy.deepcopy(all_acks);bad[0][key]=value;controls.append(not ack_check(bad,8,count,test_cuts))
    bad=copy.deepcopy(all_acks);bad.pop();controls.append(not ack_check(bad,8,count,test_cuts))
    bad=copy.deepcopy(all_acks);next(x for x in bad if x['kind']=='recovered')['kind']='normal';controls.append(not ack_check(bad,8,count,test_cuts))
    gates={'canonical':exact_text and all(v['canonical_exact'] for v in checks.values()),'acceptance':all(v['acceptance'] for v in checks.values()),'durable':all(v['durable_table_exact'] for v in checks.values()),'crash_ack_control':all(v['crash_ack'] for v in checks.values()) and all(controls)}
    result={'gates':gates,'gate_pass':all(gates.values()),'text_exact':exact_text,'text_misses':sum(a!=b for a,b in zip(receipts,truth,strict=True)),'checks':checks,'canonical':len(truth),'input_rows':count,'acceptance':len(items),'invalid':4*S,'duplicates':S,'counts':dict(counts),'event_strata':dict(strata),'states':len(expected['states']),'nonces':len(expected['nonces']),'outbox':len(expected['outbox']),'controls_rejected':sum(controls),'actual_exits':len(test_cuts),'timing':timing}
    out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
