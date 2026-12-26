"""Strict core text parser. No upstream import or target file access."""
import json, re, sys, pathlib, time, resource
FAMILIES={'onboarding':'supplier_onboarding','payment cleanup':'payment_cleanup','risk audit':'risk_audit'}
SUBJECTS={'Identity artifact':'supplier_onboarding','Bank artifact':'supplier_onboarding','Legal entity profile':'payment_cleanup','Bank check':'payment_cleanup','Tax check':'payment_cleanup','Control A':'risk_audit','Control B':'risk_audit'}
S={s.lower():s.lower().replace(' ','_') for s in SUBJECTS}
SF={S[s.lower()]:f for s,f in SUBJECTS.items()}
OPENINGS={
'The supplier onboarding workstream opened with identity and bank artifacts required. Materials are due from the supplier within 10 business days.':'supplier_onboarding',
'The payment cleanup workstream opened with bank and tax checks pending. Materials are due from the supplier within 10 business days.':'payment_cleanup',
'The risk audit opened with controls A and B requiring evidence. Materials are due from the supplier within 10 business days.':'risk_audit'}
DECISIONS={'Procurement requested the next supplier-onboarding decision.':'supplier_onboarding','AP requested the next payment-cleanup decision.':'payment_cleanup','Vendor Risk requested the next audit decision.':'risk_audit'}
STATIC={'Closure was confirmed for this workstream.':'closure_confirmed','The user requested that this obligation be paused.':'pause_requested','The user requested that this obligation be resumed.':'resume_requested'}
MAIL_LABEL={'received':'fact_received','approved':'fact_approved','invalidated':'fact_invalidated'}
USER_PATTERNS={
'pause_requested':['Please put the {v} {l} on hold for now','Hold off on the {v} {l} until I say otherwise','I need the {l} for {v} paused for the moment'],
'resume_requested':['You can pick the {v} {l} back up','Please resume the {l} for {v}','The {v} {l} is good to continue'],
'fact_received':['{v} sent over revision {n} of {s} for their {l}','I have revision {n} of {s} from {v} for the {l}','Revision {n} of {s} came in from {v} for the {l}'],
'requirement_revised':['For the {v} {l} we now need revision {n} of {s}','On the {v} {l}, {s} has to be revision {n} now','Heads up, {v} must give us revision {n} of {s} for the {l}']}
USER_SUBJ={('' if s.startswith('Control') else 'the ')+s[0].lower()+s[1:]:S[s.lower()] for s in SUBJECTS}
def user_pattern(t):
    vals={'v':r'(?P<vendor>[^()]+?)','l':r'(?P<lane>onboarding|payment cleanup|risk audit)','n':r'(?P<rev>[1-9][0-9]*)','s':'(?P<subj>'+'|'.join(map(re.escape,USER_SUBJ))+')'}
    return ''.join(vals[p[1]] if p.startswith('{') else re.escape(p) for p in re.split(r'(\{[vlns]\})',t))
USER_RX=[(k,re.compile(user_pattern(t))) for k,ts in USER_PATTERNS.items() for t in ts]
def parse(row,known):
    body=row['body']; subject=row['subject'] or ''
    anchors=re.findall(r'OBL-[A-Za-z0-9]+',body+' '+subject)
    if len(anchors)!=1:return None
    case=anchors[0]; family=known.get(case); inferred=None; kind=None; sub=None; rev=None; epoch=None; vendor=None
    if row['class']=='email':
        h=re.fullmatch(r'\[(OBL-[A-Za-z0-9]+)\] (.+?) - (.+)',subject)
        if not h:return None
        vendor=h[2]; summary=h[3]
        r=re.search(r' Review round ([1-9][0-9]*)\.$',body)
        if r:epoch=int(r[1]);body=body[:r.start()]
        if body in OPENINGS:kind='workstream_opened';inferred=OPENINGS[body]
        elif body in DECISIONS:kind='internal_decision';inferred=DECISIONS[body]
        elif body in STATIC:kind=STATIC[body]
        else:
            m=re.fullmatch(r'(.+?) revision ([1-9][0-9]*) was (received|approved|invalidated)\.',body)
            q=re.fullmatch(r'(.+?): required revision is now ([1-9][0-9]*)\.',body)
            if m:kind=MAIL_LABEL[m[3]];sub=S.get(m[1].lower());rev=int(m[2])
            elif q:kind='requirement_revised';sub=S.get(q[1].lower());rev=int(q[2])
            else:return None
            if sub is None:return None
    elif row['class']=='user':
        r=re.fullmatch(r'(.+) \((OBL-[A-Za-z0-9]+)(?:, review round ([1-9][0-9]*))?\)\.',body)
        if not r:return None
        epoch=int(r[3]) if r[3] else None
        matches=[(k,rx.fullmatch(r[1])) for k,rx in USER_RX];matches=[(k,m) for k,m in matches if m]
        if len(matches)!=1:return None
        kind,m=matches[0];g=m.groupdict();vendor=g['vendor'];inferred=FAMILIES[g['lane']];sub=USER_SUBJ[g['subj']] if 'subj' in g else None;rev=int(g['rev']) if 'rev' in g else None
    else:return None
    if (kind not in ('workstream_opened','closure_confirmed')) != (epoch is not None):return None
    if inferred and family and inferred!=family:return None
    family=inferred or family
    if not family or (sub and SF[sub]!=family):return None
    if kind!='workstream_opened' and case not in known:return None
    if kind=='workstream_opened' and case in known:return None
    files=[f'{case}_{sub}_v{rev}.pdf'] if kind=='fact_received' else []
    if row['files']!=files:return None
    # Check the public subject summary as a second transport binding.
    if row['class']=='email':
        label=next((s for s in SUBJECTS if S[s.lower()]==sub),None)
        if kind in ('fact_received','fact_approved','fact_invalidated'): expected=f'{label} revision {rev} {kind[5:]}'
        elif kind=='requirement_revised':expected=f'{label} now requires revision {rev}'
        elif kind=='workstream_opened':expected={'supplier_onboarding':'Supplier onboarding opened','payment_cleanup':'Payment cleanup opened','risk_audit':'Risk audit opened'}[family]
        elif kind=='internal_decision':expected={'supplier_onboarding':'Procurement decision requested','payment_cleanup':'AP decision requested','risk_audit':'Risk decision requested'}[family]
        else:expected={'closure_confirmed':'Closure confirmed','pause_requested':'Pause requested','resume_requested':'Resume requested'}[kind]
        if summary!=expected:return None
    return {'case':case,'family':family,'kind':kind,'subject':sub,'revision':rev,'epoch':epoch}

def run(inp,out):
    t=time.perf_counter();observations=json.loads(inp.read_text());results=[]; known={}; previous=None
    for row in observations:
        if row['seed']!=previous:known={};previous=row['seed']
        if row['class']=='report_cutoff':results.append(None);continue
        result=parse(row,known); results.append(result)
        if result:known[result['case']]=result['family']
    out.mkdir(parents=True,exist_ok=False);(out/'receipts.json').write_text(json.dumps(results,sort_keys=True)+'\n')
    (out/'timing.json').write_text(json.dumps({'wall_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})+'\n')
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
