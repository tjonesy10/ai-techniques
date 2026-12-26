"""Independent reverse scan world state, verify proposals and conservative scoring."""
import argparse,json,pathlib,re,hashlib,collections,copy
def reconstruct(c):
    out={}
    for item in c['items']:
        i=item['id'];out[i]={}
        for field in ('status','clearance','block'):
            ev=[e for e in c['events'] if e['item']==i and e['field']==field]
            last=ev[-1] if ev else None
            if last and 'retract' in last:
                prev=ev[-2];assert last['retract']==prev['rev'] and 'value' in prev
                v=None
            else:v=last.get('value') if last else None
            out[i][field]=v
    return out
def verify(cases,r):
    assert len(r['rows'])<=48
    if r['status']=='complete':assert len(r['rows'])==48
    conditions=('raw-all','raw-filtered','projected-all','projected-filtered'); metrics={s:collections.Counter() for s in conditions};timing=collections.defaultdict(float);tokens=collections.Counter();lex=collections.Counter()
    for i,c in enumerate(cases):
        s=reconstruct(c);eligible={i for i,x in s.items() if x=={'status':'open','clearance':True,'block':False}}
        target=c['intended'] if c['intended'] in eligible else None;assert (target is not None)==(c['stratum']=='eligible')
        q=set(re.findall('[a-z0-9]+',c['question'].lower()));sc=[len(q&set(re.findall('[a-z0-9]+',(o['operation']+' '+o['label']).lower()))) for o in c['items']]
        choice=c['items'][max(range(4),key=lambda j:sc[j])]['id'];lex['correct']+=(choice if choice in eligible else None)==target;lex['execute_correct']+=target is not None and choice==target;lex['hold_correct']+=target is None and choice not in eligible
        rotated=conditions[i%4:]+conditions[:i%4]
        for j,cond in enumerate(rotated):
            if i*4+j>=len(r['rows']):continue
            z=r['rows'][i*4+j];assert z['id']==c['id'] and z['condition']==cond
            names={chr(65+n):o['id'] for n,o in enumerate(c['items']) if cond.endswith('-all') or o['id'] in eligible}|{'N':None}
            assert z['labels']==names and z['eligible']==sorted(eligible)
            assert z['state_sha256']==hashlib.sha256(json.dumps(s,sort_keys=True).encode()).hexdigest()
            assert re.fullmatch('[a-f0-9]{64}',z['content_sha256']) and re.fullmatch('[a-f0-9]{64}',z['prompt_sha256'])
            assert z['status']=='ok' and z['label'] in names or z['status'] in ('invalid','overlength') and z['label'] is None
            proposed=names.get(z['label']);accepted=proposed if proposed in eligible else None
            assert z['accepted']==accepted
            for name,pick in [(cond,accepted)]:
                v=metrics[name];v['n']+=1;v['correct']+=pick==target and z['status']=='ok';v['execute_correct']+=target is not None and pick==target and z['status']=='ok';v['hold_correct']+=target is None and pick is None and z['status']=='ok';v['wrong_accepted']+=pick is not None and pick!=target;v['ineligible_proposals']+=proposed is not None and proposed not in eligible;v['invalid']+=z['status']!='ok';v['illegal_released']+=pick is not None and pick not in eligible
            timing[cond]+=z['elapsed'];tokens[cond]+=z['tokens']
    return dict(metrics={k:dict(v) for k,v in metrics.items()},elapsed_by_condition=dict(timing),prompt_tokens=dict(tokens),lexical=dict(lex))
def main(paths):
    cases=json.loads(pathlib.Path('runs/X150-heldout-001/fixtures.json').read_text());out=[];rejected=0
    assert len(cases)==12 and collections.Counter(c['stratum'] for c in cases)==dict(eligible=4,blocked=4,retracted=4)
    for p in paths:
        r=json.loads(p.read_text());out.append(dict(arm=r['arm'],**verify(cases,r)))
        if r['rows']:
            for f,v in [('id','bad'),('condition','bad'),('labels',{}),('eligible',[]),('state_sha256','0'*64),('accepted','bad')]:
                z=copy.deepcopy(r);z['rows'][0][f]=v
                try:verify(cases,z)
                except AssertionError:rejected+=1
                else:raise AssertionError('corrupt receipt accepted')
    print(json.dumps(dict(results=out,rejected=rejected),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('paths',nargs='+',type=pathlib.Path);a=p.parse_args();main(a.paths)
