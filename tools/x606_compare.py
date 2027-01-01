"""Strict canonical reference grading, separate from operational authority."""
import copy,json,sys
from pathlib import Path
from tools.x606_reference import frozen,FROZEN,IDS,REV,GRADER_SHA
from tools.x602_reference import name_hash
BASE={'answer_correct':0,'operational_releases':0}
def scope(refs):
    if refs['revision']!=REV or refs['frozen_sha256']!=FROZEN or refs['evaluator_source']['sha256']!=GRADER_SHA or tuple(r['scene_id'] for r in refs['references'])!=IDS:raise ValueError('reference scope')
    items,ps=frozen()
    for it,r in zip(items,refs['references'],strict=True):
        if (it['task_id'],it['variant'])!=(r['task_id'],r['variant']) or r['source']['path']!='data/benchmark/main/scenes_private/'+it['scene_id']+'/ground_truth.json':raise ValueError('reference identity')
    return items,ps
def hashed_sets(rows):
    return {frozenset(map(name_hash,s)) for s in rows}
def compare(refs):
    items,ps=scope(refs);rows=[]
    for it,p,r in zip(items,ps,refs['references'],strict=True):
        q=p['proposal'];ns={name_hash(n['name']) for n in q['nodes']};es={(name_hash(e['source']),name_hash(e['target'])) for e in q['edges']};g=set(map(tuple,r['edges']))
        ax=p['axes'];rec=p['graph_receipt']
        sets=None if r['valid_sets'] is None else set(map(frozenset,r['valid_sets']))
        mins=None if sets is None else {s for s in sets if len(s)==min(map(len,sets),default=0)}
        answer=p['answer'];status='hold'
        if answer is not None:
            if sets is None:status='unavailable'
            elif it['task_id']=='identification__n_valid_adjustment_sets':status='correct' if type(answer['n']) is int and answer['n']==len(sets) else 'wrong'
            elif it['task_id']=='identification__all_minimal_adjustment_sets':status='correct' if sets and hashed_sets(answer['adjustment_sets'])==mins else 'wrong'
            else:raise ValueError('task scope')
        rows.append(dict(scene_id=it['scene_id'],task_id=it['task_id'],variant=it['variant'],nodes_exact=ns==set(r['nodes']),directed_exact=es==g,edges_reference=len(g),edges_matched=len(es&g),observed_exact=None if r['observed'] is None else {name_hash(x['name']) for x in ax if x['conceptual']=='observed'}==set(r['observed']),latent_exact=None if r['latent'] is None else {name_hash(x['name']) for x in ax if x['conceptual']=='latent'}==set(r['latent']),query_exact=None if r['query'] is None else list(map(name_hash,q['query']))==r['query'],physical_reference=False,measured_main=sum(x['measured']=='main' for x in ax),measured_calibration_only=sum(x['measured']=='calibration_only' for x in ax),publisher_identifiable=r['identifiable'],count_reference=None if sets is None else len(sets),count_proposed=rec['count'],sets_exact=None if sets is None else hashed_sets(rec['all_sets'])==sets,minimum_exact=None if mins is None else hashed_sets(rec['minimum_cardinality'])==mins,answer_status=status,operational='HOLD'))
    return dict(rows=rows,baseline=BASE)
def verify(refs,claim):
    try:
        items,ps=scope(refs)
        if set(claim)!={'rows','baseline'} or claim['baseline']!=BASE or len(claim['rows'])!=len(IDS):return False
        for it,p,r,c in zip(items,ps,refs['references'],claim['rows'],strict=True):
            q=p['proposal'];ax={x['name']:x for x in p['axes']}
            if len(ax)!=len(q['nodes']) or any(ax[n['name']]['conceptual']!=n['conceptual'] for n in q['nodes']):return False
            e=sorted((name_hash(x['source']),name_hash(x['target'])) for x in q['edges']);g=sorted(map(tuple,r['edges']))
            def canon(rows,hash_names=False):return sorted(sorted(name_hash(n) if hash_names else n for n in ss) for ss in rows)
            valid=None if r['valid_sets'] is None else canon(r['valid_sets']);rec=p['graph_receipt']
            minimum=None if valid is None else [s for s in valid if len(s)==min(map(len,valid),default=0)]
            a=p['answer'];status='hold'
            if a is not None:
                if valid is None:status='unavailable'
                elif it['task_id'].endswith('__n_valid_adjustment_sets') and set(a)=={'n'}:status='correct' if type(a['n']) is int and a['n']==len(valid) else 'wrong'
                elif it['task_id'].endswith('__all_minimal_adjustment_sets') and set(a)=={'adjustment_sets'}:status='correct' if valid and canon(a['adjustment_sets'],True)==minimum else 'wrong'
                else:return False
            expected=dict(scene_id=it['scene_id'],task_id=it['task_id'],variant=it['variant'],nodes_exact=sorted(name_hash(n['name']) for n in q['nodes'])==sorted(r['nodes']),directed_exact=e==g,edges_reference=len(g),edges_matched=sum(x in g for x in e),observed_exact=None if r['observed'] is None else sorted(name_hash(n) for n,v in ax.items() if v['conceptual']=='observed')==sorted(r['observed']),latent_exact=None if r['latent'] is None else sorted(name_hash(n) for n,v in ax.items() if v['conceptual']=='latent')==sorted(r['latent']),query_exact=None if r['query'] is None else list(map(name_hash,q['query']))==r['query'],physical_reference=False,measured_main=len([v for v in ax.values() if v['measured']=='main']),measured_calibration_only=len([v for v in ax.values() if v['measured']=='calibration_only']),publisher_identifiable=r['identifiable'],count_reference=None if valid is None else len(valid),count_proposed=rec['count'],sets_exact=None if valid is None else canon(rec['all_sets'],True)==valid,minimum_exact=None if minimum is None else canon(rec['minimum_cardinality'],True)==minimum,answer_status=status,operational='HOLD')
            if json.dumps(c,sort_keys=True)!=json.dumps(expected,sort_keys=True):return False
        return True
    except (KeyError,TypeError,ValueError):return False
def audit(refs):
    out=compare(refs)
    if not verify(refs,out):raise ValueError('independent comparison mismatch')
    n=0
    for k,v in [('scene_id','unrelated'),('variant','changed'),('directed_exact','yes'),('edges_matched',-1),('observed_exact','yes'),('query_exact','yes'),('sets_exact','yes'),('minimum_exact','yes'),('count_reference',-1),('answer_status','accepted'),('operational','RELEASE'),('physical_reference',True)]:
        bad=copy.deepcopy(out);bad['rows'][0][k]=v
        if verify(refs,bad):raise AssertionError(k)
        n+=1
    for k,v in [('revision','0'*40),('frozen_sha256',{}),('evaluator_source',{'sha256':'0'*64})]:
        bad=copy.deepcopy(refs);bad[k]=v
        if verify(bad,out):raise AssertionError(k)
        n+=1
    return dict(**out,mutations_rejected=n)
if __name__=='__main__':
    print(json.dumps(audit(json.loads(Path(sys.argv[1]).read_text())),sort_keys=True,indent=2))
