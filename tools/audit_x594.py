"""Independent adjacency-matrix recount and fixed-receipt mutation audit."""
import copy,hashlib,itertools,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/X594-dev-001'
PROPOSAL_HASH='999ffc00d633209c34d882dd8c42dc6954f58aa2f44088d078dad120efc7e1d4'
REFERENCE_HASH='e81099039abfd0cd34c2728154fd0dee81be9e30c35b513585567ff219c34502'
def canon(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def check(p_bytes,r_bytes,rows):
    assert hashlib.sha256(p_bytes).hexdigest()==PROPOSAL_HASH
    assert hashlib.sha256(r_bytes).hexdigest()==REFERENCE_HASH
    ps=json.loads(p_bytes); ref=json.loads(r_bytes); rs=ref['references']
    assert len(ps)==len(rs)==len(rows)==6
    counts=dict(nodes=0,edges=0,directed_exact=0,skeleton_exact=0,sketch_exact=0,conditional_conceptual_exact=0,operational_holds=0)
    for p,r,a in zip(ps,rs,rows):
        assert p['scene_id']==r['scene_id']==a['scene_id'] and p['task_id']==r['task_id']==a['task_id']
        nodes=sorted(r['nodes']); assert len(nodes)==len(set(nodes)) and sorted(p['variables'])==nodes
        pairs=list(itertools.product(nodes,repeat=2))
        pe=[[e['source'],e['target']] for e in p['edges']]
        ge=r['edges']; assert len(pe)==len({tuple(e) for e in pe}) and len(ge)==len({tuple(e) for e in ge})
        assert all(u in nodes and v in nodes and u!=v for u,v in pe+ge)
        pm=[int([u,v] in pe) for u,v in pairs]; gm=[int([u,v] in ge) for u,v in pairs]
        sm=lambda es:[int([u,v] in es or [v,u] in es) for u,v in itertools.combinations(nodes,2)]
        assert a['nodes_exact'] is True and a['directed_exact']==(pm==gm) and a['skeleton_exact']==(sm(pe)==sm(ge))
        assert a['missing']==[list(pair) for pair,x,y in zip(pairs,pm,gm) if y and not x]
        assert a['extra']==[list(pair) for pair,x,y in zip(pairs,pm,gm) if x and not y]
        assert a['operational_disposition']==p['disposition']
        counts['nodes']+=len(nodes); counts['edges']+=sum(gm);counts['directed_exact']+=pm==gm;counts['skeleton_exact']+=sm(pe)==sm(ge)
        if p['response'] is None:
            assert p['disposition']=='HOLD' and a['task_exact'] is None
            pred=p['estimand']['conditional_conceptual_identifiable']; gold=r['identification']['identifiable'];assert type(pred)==type(gold)==bool
            assert a['conditional_conceptual_exact']==(pred==gold)
            counts['conditional_conceptual_exact']+=pred==gold; counts['operational_holds']+=1
        else:
            if p['output_variant']=='edges_only':
                ans=[[e['from'],e['to']] for e in p['response']['edges']]
                predicted=[int(list(pair) in ans) for pair in pairs]; target=gm
            else:
                ans=[[e['a'],e['b']] for e in p['response']['skeleton_edges']]
                predicted=sm(ans);target=sm(ge)
            both=sum(x*y for x,y in zip(predicted,target)); total=sum(predicted)+sum(target)
            assert a['task_exact']==(predicted==target) and a['task_f1']==(2*both/total if total else 1)
            assert a['conditional_conceptual_exact'] is None
            counts['sketch_exact']+=predicted==target
    return counts

def audit():
    pb=(ROOT/'runs/X593-dev-001/proposals.json').read_bytes(); rb=(RUN/'references.json').read_bytes()
    rows=json.loads((RUN/'comparison.json').read_bytes()); counts=check(pb,rb,rows)
    mutants=[]
    for modify in [lambda r:r['references'][0]['edges'].reverse(),lambda r:r['references'][0]['identification'].update(identifiable=False),lambda r:r['references'][0]['source'].update(sha256='0'*64),lambda r:r['references'][1].update(scene_id='scene_000089')]:
        r=json.loads(rb);modify(r);mutants.append((pb,canon(r),rows))
    for field,bad,index in [('directed_exact',False,0),('task_exact',False,1),('conditional_conceptual_exact',False,3),('operational_disposition','PROPOSE',0),('task_f1',0.5,2)]:
        rr=copy.deepcopy(rows);rr[index][field]=bad;mutants.append((pb,rb,rr))
    rejects=0
    for args in mutants:
        try:check(*args)
        except AssertionError:rejects+=1
    assert rejects==len(mutants)
    return {**counts,'mutations_rejected':rejects,'gates':[True]*6}
if __name__=='__main__':print(json.dumps(audit(),sort_keys=True,indent=2))
