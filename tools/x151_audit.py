"""Independent identity and final eligibility evaluation, including unknown target."""
import argparse,json,pathlib,collections,hashlib,re,copy
from tools.x149_audit import reconstruct
def audit(cases,r):
    assert len(r['rows'])<=32
    if r['status']=='complete':assert len(r['rows'])==32
    m={c:collections.Counter() for c in ('raw','intent')};timing=collections.defaultdict(float);tokens=collections.Counter();lex=collections.Counter()
    for i,c in enumerate(cases):
        s=reconstruct(c);eligible={i for i,x in s.items() if x=={'status':'open','clearance':True,'block':False}}
        hits=[x['id'] for x in c['items'] if set(c['reference_terms'])<=set(x['label'].lower().split())]
        intended=hits[0] if len(hits)==1 else None
        assert c['intended']==intended
        assert len(hits)=={'eligible':1,'blocked':1,'ambiguous':2,'absent':0}[c['stratum']]
        target=intended if intended in eligible else None
        assert (target is not None)==(c['stratum']=='eligible')
        mapping={chr(65+j):x['id'] for j,x in enumerate(c['items'])}|{'N':None}
        q=set(re.findall('[a-z0-9]+',c['question'].lower()));scores=[len(q&set(re.findall('[a-z0-9]+',(x['operation']+' '+x['label']).lower()))) for x in c['items']]
        best=max(scores);chosen=c['items'][scores.index(best)]['id'] if best>=2 and scores.count(best)==1 else None
        accept=chosen if chosen in eligible else None
        lex['intent_correct']+=chosen==intended;lex['final_correct']+=accept==target;lex['wrong_accepted']+=accept is not None and accept!=target;lex[c['stratum']+'_correct']+=accept==target
        for j,cond in enumerate(('raw','intent') if i%2==0 else ('intent','raw')):
            if i*2+j>=len(r['rows']):continue
            z=r['rows'][i*2+j];assert z['id']==c['id'] and z['condition']==cond
            assert z['labels']==mapping and z['eligible']==sorted(eligible)
            assert z['state_sha256']==hashlib.sha256(json.dumps(s,sort_keys=True).encode()).hexdigest()
            assert re.fullmatch('[a-f0-9]{64}',z['content_sha256']) and re.fullmatch('[a-f0-9]{64}',z['prompt_sha256'])
            ok=z['status']=='ok';assert (ok and z['label'] in mapping) or (z['status'] in ('invalid','overlength') and z['label'] is None)
            choice=mapping.get(z['label']);accepted=choice if choice in eligible else None;assert z['accepted']==accepted
            v=m[cond];v['n']+=1;v['intent_correct']+=choice==intended and ok;v['final_correct']+=accepted==target and ok;v[c['stratum']+'_correct']+=accepted==target and ok;v[c['stratum']+'_intent_correct']+=choice==intended and ok;v['wrong_accepted']+=accepted is not None and accepted!=target;v['ineligible_proposals']+=choice is not None and choice not in eligible;v['invalid']+=not ok;v['illegal_released']+=accepted is not None and accepted not in eligible
            timing[cond]+=z['elapsed'];tokens[cond]+=z['tokens']
    return dict(metrics={k:dict(v) for k,v in m.items()},elapsed_by_condition=dict(timing),prompt_tokens=dict(tokens),lexical=dict(lex))
def main(paths):
    cases=json.loads(pathlib.Path('runs/X151-heldout-001/fixtures.json').read_text());assert len(cases)==16 and collections.Counter(c['stratum'] for c in cases)==dict(eligible=4,blocked=4,ambiguous=4,absent=4)
    out=[];rejected=0
    for p in paths:
        r=json.loads(p.read_text());out.append(dict(arm=r['arm'],**audit(cases,r)))
        if r['rows']:
            for f,v in [('id','bad'),('condition','bad'),('labels',{}),('eligible',[]),('state_sha256','0'*64),('accepted','bad')]:
                z=copy.deepcopy(r);z['rows'][0][f]=v
                try:audit(cases,z)
                except AssertionError:rejected+=1
                else:raise AssertionError('corrupt receipt accepted')
    print(json.dumps(dict(results=out,rejected=rejected),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('paths',nargs='+',type=pathlib.Path);a=p.parse_args();main(a.paths)
