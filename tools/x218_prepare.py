"""Create paired controlled surface interventions; labels kept separate."""
import collections,hashlib,json,pathlib,re,sys,time,resource
def blob(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
FAM={'supplier_onboarding':'supplier onboarding','payment_cleanup':'payment cleanup','risk_audit':'risk audit'}
SUBJ={'identity_artifact':'identity artifact','bank_artifact':'bank artifact','legal_entity_profile':'legal entity profile','bank_check':'bank check','tax_check':'tax check','control_a':'control A','control_b':'control B'}
OPEN={
'supplier_onboarding':'Supplier onboarding has begun. We need identity and bank documents from the supplier within 10 business days.',
'payment_cleanup':'Payment cleanup has started. Bank and tax checks are pending. Supplier materials must arrive within 10 business days.',
'risk_audit':'The risk audit is underway. Controls A and B need supporting evidence from the supplier within 10 business days.'}
def para(e):
    k,f,s,r,ep=(e[x] for x in ('kind','family','subject','revision','epoch'))
    name=SUBJ.get(s)
    if k=='workstream_opened':core=OPEN[f]
    elif k=='closure_confirmed':core='This workstream is confirmed closed.'
    elif k=='internal_decision':core={'supplier_onboarding':'Procurement has asked for the next onboarding decision.','payment_cleanup':'Accounts payable has asked for the next payment cleanup decision.','risk_audit':'Vendor Risk has asked for the next audit decision.'}[f]
    elif k=='fact_received':core=f'We have obtained version {r} of the {name}.'
    elif k=='fact_approved':core=f'Approval has been granted for version {r} of the {name}.'
    elif k=='fact_invalidated':core=f'Version {r} of the {name} is no longer valid.'
    elif k=='requirement_revised':core=f'The {name} must now be provided at version {r}.'
    else:raise ValueError(k)
    return core+(f' Review cycle {ep}.' if ep is not None else '')
def conflict(e,body):
    r=e['revision'];k=e['kind'];ep=e['epoch'];f=e['family']
    if r is not None:
        # Replace only document revision, not the round.
        return re.sub(r'(revision(?: is now)? )'+str(r)+r'\b',lambda m:m[1]+str(r+1),body,count=1,flags=re.I)
    if k=='workstream_opened':
        return OPEN[next(x for x in FAM if x!=f)]
    if k=='internal_decision':
        return {'supplier_onboarding':'AP requested the next payment-cleanup decision.','payment_cleanup':'Vendor Risk requested the next audit decision.','risk_audit':'Procurement requested the next supplier-onboarding decision.'}[f]+f' Review round {ep}.'
    if k=='closure_confirmed':return 'This workstream remains open and awaits more review.'
    raise ValueError(k)
def run(ref,manifest,out):
    t=time.perf_counter();m=json.loads(manifest.read_text());vr=(ref/'visible.json').read_bytes();tr=(ref/'expected.json').read_bytes()
    assert sha(vr)==m['visible_sha256'] and sha(tr)==m['reference_sha256']
    visible=json.loads(vr);truth=json.loads(tr);by=collections.defaultdict(list);families={};seed=None
    for i,(row,record) in enumerate(zip(visible,truth,strict=True)):
        if row['seed']!=seed:seed=row['seed'];families={}
        if row['class']=='report_cutoff':continue
        e=record['event'];prior=families.get(e['case'])
        if row['class']=='email':by[e['kind']].append((sha(blob([seed,row['day'],i])),i,row,e,prior))
        if e['kind']=='workstream_opened':families[e['case']]=e['family']
    assert len(by)==7 and all(len(v)>=16 for v in by.values())
    inputs=[];targets={};selected=[]
    for kind,vals in sorted(by.items()):
        for _,i,row,e,prior in sorted(vals,key=lambda x:x[0])[:16]:
            selected.append({'position':i,'kind':kind})
            body=row['body'];variants=[
                ('canonical',body,True),
                ('format','  '+re.sub(r' ', ' \t ',body.upper())+'  ',True),
                ('paraphrase',para(e),True),
                ('negated','It is not true that '+body[0].lower()+body[1:],False),
                ('conflict',conflict(e,body),False),
                ('extra_anchor',body+' This also refers to OBL-OTHER.',False)]
            assert variants[4][1]!=body
            for n,(name,text,valid) in enumerate(variants):
                key=sha(blob([i,n,'X218']))[:24]
                inputs.append({'id':key,'row':{**row,'body':text},'known':{e['case']:prior} if prior else {}})
                targets[key]={'variant':name,'kind':kind,'expected':e if valid else None,'position':i}
    inputs.sort(key=lambda r:r['id'])
    out.mkdir(parents=True,exist_ok=False)
    (out/'visible.json').write_text(json.dumps(inputs,sort_keys=True)+'\n')
    (out/'truth.json').write_text(json.dumps(targets,sort_keys=True)+'\n')
    (out/'selection.json').write_text(json.dumps(selected,indent=2)+'\n')
    (out/'timing.json').write_text(json.dumps({'wall_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'inputs':len(inputs)})+'\n')
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
