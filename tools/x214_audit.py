"""Census check against independently generated typed target, with controls."""
import json,pathlib,sys,time,resource,collections,copy,hashlib
from tools.x214_run import parse

def main(prep,first,repeat,out):
    t=time.perf_counter()
    read=lambda name:json.loads((prep/name).read_text())
    v,truth=read('visible.json'),read('truth.json')
    a=json.loads((first/'receipts.json').read_text());b=json.loads((repeat/'receipts.json').read_text())
    assert len(v)==len(truth)==len(a)==len(b)
    assert (first/'receipts.json').read_bytes()==(repeat/'receipts.json').read_bytes()
    source_summary=read('summary.json')
    counts=collections.defaultdict(collections.Counter)
    open_cases={}; typed_known=set(); text_known=set(); current=None
    families={'identity_artifact':'supplier_onboarding','bank_artifact':'supplier_onboarding','bank_check':'payment_cleanup','tax_check':'payment_cleanup','legal_entity_profile':'payment_cleanup','control_a':'risk_audit','control_b':'risk_audit'}
    wrong=[]
    for i,(row,target,pred) in enumerate(zip(v,truth,a)):
        if current!=row['seed']:current=row['seed'];open_cases={};typed_known=set();text_known=set()
        c=counts['public' if source_summary[str(current)]['public'] else 'fresh']
        assert set(row)==({'seed','day','slot','class'} if row['class']=='report_cutoff' else {'seed','day','slot','class','subject','body','files'})
        if target is None:
            assert row['class']=='report_cutoff' and pred is None
            c['case_cutoffs']+=len(open_cases)
            c['baseline_known_cutoffs']+=len(set(open_cases)&typed_known)
            c['text_known_cutoffs']+=len(set(open_cases)&text_known)
            continue
        c['observations']+=1
        if pred==target:c['exact']+=1
        elif pred is None:c['abstentions']+=1
        else:c['wrong']+=1;wrong.append({'visible_index':i,'target':target,'pred':pred})
        case=target['case']
        if target['kind']=='workstream_opened':
            c['openings']+=1;open_cases[case]=target['family']
            if pred is not None and pred==target:c['text_openings_correct']+=1
        if target['subject'] in families:
            assert families[target['subject']]==target['family'];typed_known.add(case)
        if pred and pred['family']==target['family']:text_known.add(case)
        if target['kind']=='closure_confirmed':open_cases.pop(case,None)
    idx=next(i for i,x in enumerate(truth) if x and x['kind']=='workstream_opened')
    opening=copy.deepcopy(v[idx]);opening_case=truth[idx]['case']
    idx2=next(i for i,x in enumerate(truth) if x and x['kind']=='fact_received' and v[i]['class']=='email')
    event=copy.deepcopy(v[idx2]); case=truth[idx2]['case']; known={case:truth[idx2]['family']}
    controls=[
        ({**opening,'subject':opening['subject']+' [OBL-OTHER]'},{}),
        ({**opening,'subject':opening['subject'].replace(f'[{opening_case}] ', '')},{}),
        ({**event,'body':event['body'].replace(f"revision {truth[idx2]['revision']}",'revision 0',1)},known),
        ({**opening,'body':opening['body']+' Also close or pause this.'},{}),
        (event,{case:next(f for f in set(families.values()) if f!=known[case])}),
        ({**event,'body':event['body'].replace('Review round ','Review round X')},known)
    ]
    assert parse(opening,{})==truth[idx] and parse(event,known)==truth[idx2]
    rejected=sum(parse(row,k) is None for row,k in controls)
    fresh=counts['fresh']
    gates={'public_tapes':sum(s['tape_rows'] for s in source_summary.values() if s['public'])==1668,
           'fresh_quality':fresh['exact']/fresh['observations']>=.99 and fresh['wrong']==0,
           'openings':fresh['text_openings_correct']==fresh['openings'],
           'audit':rejected==6 and a==b}
    obj={'gates':gates,'gate_pass':all(gates.values()),'counts':{k:dict(v) for k,v in counts.items()},'controls':rejected,'repeat_exact':True,'sources':source_summary,'wrong_examples':wrong[:10],'receipt_sha256':hashlib.sha256((first/'receipts.json').read_bytes()).hexdigest(),'audit_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    out.write_text(json.dumps(obj,indent=2)+'\n');print(json.dumps(obj,indent=2))
if __name__=='__main__':main(*map(pathlib.Path,sys.argv[1:]))
