"""Independent census of planned intents, source binding and durable state."""
import copy,json,pathlib,sys,collections,sqlite3
from tools.x218_prepare import blob,sha
from tools.x216_run import process
from tools.x217_run import encode_case
from tools.x224_audit import run as auth_audit
def reconstruct(ref,prep):
    rows=json.loads((ref/'visible.json').read_bytes());truth=json.loads((ref/'expected.json').read_bytes());items=json.loads((prep/'visible.json').read_bytes());labels=json.loads((prep/'labels.json').read_bytes())
    source={it['position']:it for it in items if it['envelope'] is None or labels[it['id']]['variant']=='valid'}
    assert len(source)==len(rows)==len(truth)
    out=[];nonces=[];roots={};state=[];seed=None;cases={}
    def finish(seed,cases):
        for k,c in sorted(cases.items()):
            raw=encode_case(k,c,False);state.append({'seed':seed,'case':k,'payload':json.loads(raw),'digest':sha(raw),'predecessor':roots[(seed,k)]})
    for pos,(row,y) in enumerate(zip(rows,truth)):
        if row['seed']!=seed:
            if seed is not None:finish(seed,cases)
            seed=row['seed'];cases={}
        process(row,cases)
        it=source[pos];src=sha(blob(it));e=it['envelope']
        if e is not None:
            case=(seed,e['event']['case']);pre=roots.get(case,sha(blob(['initial',*case,e['event']['family']])))
            assert pre==e['predecessor'];roots[case]=sha(blob([pre,e]));nonces.append([seed,e['nonce'],sha(blob([row,e,it['tag']]))])
        named=[]
        if y.get('action') is not None:named.append((y['case'],'observation',y['action'],y['file']))
        if 'followups' in y:
            named.extend((k,'followup',a,None) for k,a in y['followups'].items())
        for k,kind,a,fn in named:
            out.append({'id':sha(blob([seed,pos,k,kind])),'payload':{'position':pos,'seed':seed,'case':k,'kind':kind,'intent':a,'file':fn,'source_sha256':src}})
    finish(seed,cases)
    return {'states':sorted(state,key=lambda x:(x['seed'],x['case'])),'nonces':sorted(nonces),'outbox':sorted(out,key=lambda x:x['id'])}
def check(actual,target):return all(actual[k]==target[k] for k in target)
def run(ref,prep,baseline,a,b,out):
    auth_audit(ref,prep,baseline,a,b,out.with_name('auth-audit.json'));p=json.loads(out.with_name('auth-audit.json').read_text())
    target=reconstruct(ref,prep);actuals=[{k:json.loads((d/(k+'.json')).read_bytes()) for k in target} for d in (a,b)]
    checks=[check(v,target) for v in actuals]
    # Validate actual DB tables independently of export equality; every payload digest bound to decoded state.
    dbchecks=[]
    for d in (a,b):
        c=sqlite3.connect(d/'state.sqlite');meta=c.execute('SELECT source,cursor FROM meta').fetchone()
        dbchecks.append(meta==(sha((prep/'visible.json').read_bytes()),10993) and c.execute('SELECT COUNT(*) FROM canonical').fetchone()[0]==10433 and c.execute('SELECT COUNT(*) FROM acceptance').fetchone()[0]==10881 and c.execute('SELECT COUNT(*) FROM outbox').fetchone()[0]==8804 and c.execute('SELECT COUNT(*) FROM nonce').fetchone()[0]==10321 and all(sha(p)==h for p,h in c.execute('SELECT payload,digest FROM state')));c.close()
    cuts=json.loads((b/'crashes.json').read_bytes())
    bins=collections.Counter((x['stratum'],x['stage']) for x in cuts)
    crash_ok=len(cuts)==24 and len(bins)==24 and len({x['input_index'] for x in cuts})==24 and all(x['exit_code']==93 and x['observed_cursor']==x['expected_cursor']==x['input_index']+int(x['stage']==3) for x in cuts)
    ctr=[]
    for k in ('states','nonces','outbox'):
        z=copy.deepcopy(actuals[0]);z[k]=z[k][1:];ctr.append(not check(z,target))
    z=copy.deepcopy(actuals[0]);z['outbox'][0]['payload']['source_sha256']='0'*64;ctr.append(not check(z,target))
    z=copy.deepcopy(actuals[0]);z['states'][0]['predecessor']='0'*64;ctr.append(not check(z,target))
    z=copy.deepcopy(actuals[0]);z['nonces'][0][2]='0'*64;ctr.append(not check(z,target))
    gates={'canonical_acceptance':p['gate_pass'],'outbox_state_nonce':all(checks) and all(dbchecks) and len(target['outbox'])==8804,'crash':crash_ok,'controls':all(ctr)}
    result={'gates':gates,'gate_pass':all(gates.values()),'canonical_receipts':p['canonical_receipts'],'acceptance_receipts':p['acceptance_receipts'],'outbox_rows':len(target['outbox']),'state_rows':len(target['states']),'nonce_rows':len(target['nonces']),'crashes':len(cuts),'controls_rejected':sum(ctr)+p['controls_rejected']+p['policy_controls_rejected'],'durable_controls_rejected':sum(ctr),'crash_strata':dict(collections.Counter(x['stratum'] for x in cuts)),'exit_cuts':cuts,'durable_table_checks':checks,'db_checks':dbchecks,'policy_counts':p['policy_counts']}
    out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
