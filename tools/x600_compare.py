"""Compare frozen candidates, not ground-truth-dependent repairs."""
import copy,json,sys
from pathlib import Path
from tools.x600_reference import frozen,IDS,FROZEN,REV,GRADER_SHA
def family(x):
    return {tuple(sorted(v)) for v in x}
def compare(refs):
    items,proposals=frozen()
    if refs['revision']!=REV or refs['frozen_sha256']!=FROZEN or refs['evaluator_source']['sha256']!=GRADER_SHA or tuple(r['scene_id'] for r in refs['references'])!=IDS:raise ValueError('reference scope')
    rows=[]
    for it,p,r in zip(items,proposals,refs['references'],strict=True):
        if (it['task_id'],it['variant'])!=(r['task_id'],r['variant']) or r['source']['path']!='data/benchmark/main/scenes_private/'+it['scene_id']+'/ground_truth.json':raise ValueError('reference identity')
        q=p['proposal'];ns={n['name'] for n in q['nodes']};es={(e['source'],e['target']) for e in q['edges']}
        g=set(map(tuple,r['edges']));v=set(r['nodes'])
        # Conceptual-only includes task-declared variables, not physical observation.
        pred_obs={n['name'] for n in q['nodes'] if n['status'] in ('observed','conceptual_only')}
        pred_lat={n['name'] for n in q['nodes'] if n['status']=='latent'}
        result=p['graph_receipt']
        if p['operational']!='HOLD' or q['operational']!='HOLD' or (result and result['operational']!='HOLD'):raise ValueError('unauthorized output')
        rows.append(dict(scene_id=it['scene_id'],task_id=it['task_id'],nodes_exact=ns==v,directed_exact=es==g,
            edges_proposed=len(es),edges_reference=len(g),edges_matched=len(es&g),
            missing_edges=sorted(map(list,g-es)),extra_edges=sorted(map(list,es-g)),
            observed_exact=None if r['observed'] is None else pred_obs==set(r['observed']),
            latent_exact=None if r['latent'] is None else pred_lat==set(r['latent']),
            query_exact=None if r['query'] is None else q['query']==r['query'],
            family_exact=None if result is None or r['valid_sets'] is None else family(result['all_sets'])==family(r['valid_sets']),
            proposed_set_count=None if result is None else result['count'],reference_set_count=None if r['valid_sets'] is None else len(r['valid_sets']),
            publisher_identifiable=r['identifiable'],answer_status=('correct' if es==g else 'wrong') if q['kind']=='skeleton' else 'hold',
            operational='HOLD'))
    return {'rows':rows,'all_hold_baseline':{'graph_coverage':0,'answer_coverage':0,'operational_releases':0}}
def verify(refs,claimed):
    # Independent per-row checks against frozen source and separate reference.
    try:
        items,ps=frozen()
        if refs['revision']!=REV or refs['frozen_sha256']!=FROZEN or refs['evaluator_source']['sha256']!=GRADER_SHA:return False
        if set(claimed)!={'rows','all_hold_baseline'} or len(claimed['rows'])!=4 or len(refs['references'])!=4:return False
        if claimed['all_hold_baseline']!={'graph_coverage':0,'answer_coverage':0,'operational_releases':0}:return False
        for it,p,r,c in zip(items,ps,refs['references'],claimed['rows'],strict=True):
            if not(it['scene_id']==r['scene_id']==c['scene_id'] and it['task_id']==r['task_id']==c['task_id'] and it['variant']==r['variant']):return False
            if r['source']['path']!='data/benchmark/main/scenes_private/'+it['scene_id']+'/ground_truth.json':return False
            q=p['proposal'];a=[(e['source'],e['target']) for e in q['edges']];b=[tuple(e) for e in r['edges']]
            result=p['graph_receipt']
            expected={'scene_id':it['scene_id'],'task_id':it['task_id'],'nodes_exact':sorted(n['name'] for n in q['nodes'])==sorted(r['nodes']),
                'directed_exact':sorted(a)==sorted(b),'edges_proposed':len(a),'edges_reference':len(b),'edges_matched':sum(e in b for e in a),
                'missing_edges':sorted([list(e) for e in b if e not in a]),'extra_edges':sorted([list(e) for e in a if e not in b]),
                'observed_exact':None if r['observed'] is None else sorted(n['name'] for n in q['nodes'] if n['status'] in ('observed','conceptual_only'))==sorted(r['observed']),
                'latent_exact':None if r['latent'] is None else sorted(n['name'] for n in q['nodes'] if n['status']=='latent')==sorted(r['latent']),
                'query_exact':None if r['query'] is None else q['query']==r['query'],
                'family_exact':None if result is None or r['valid_sets'] is None else sorted(map(sorted,result['all_sets']))==sorted(map(sorted,r['valid_sets'])),
                'proposed_set_count':None if result is None else result['count'],'reference_set_count':None if r['valid_sets'] is None else len(r['valid_sets']),
                'publisher_identifiable':r['identifiable'],'answer_status':('correct' if sorted(a)==sorted(b) else 'wrong') if q['kind']=='skeleton' else 'hold',
                'operational':'HOLD'}
            if json.dumps(c,sort_keys=True)!=json.dumps(expected,sort_keys=True):return False
        return True
    except (KeyError,TypeError,ValueError):return False
def audit(refs):
    out=compare(refs)
    if not verify(refs,out):raise ValueError('independent compare mismatch')
    rejected=0
    for key,value in [('scene_id','unrelated'),('task_id','other'),('nodes_exact',None),('directed_exact',None),('edges_matched',-1),('missing_edges',[['invented','edge']]),('extra_edges',[['invented','edge']]),('family_exact','yes'),('observed_exact','yes'),('operational','RELEASE'),('answer_status','accepted')]:
        v=copy.deepcopy(out);v['rows'][0][key]=value
        if verify(refs,v):raise AssertionError(key)
        rejected+=1
    for key,value in [('revision','0'*40),('frozen_sha256',{}),('evaluator_source',{'sha256':'0'*64})]:
        r=copy.deepcopy(refs);r[key]=value
        if verify(r,out):raise AssertionError(key)
        rejected+=1
    return dict(**out,mutations_rejected=rejected)
if __name__=='__main__':
    print(json.dumps(audit(json.loads(Path(sys.argv[1]).read_text())),sort_keys=True,indent=2))
