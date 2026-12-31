"""Evaluate untouched X601 hypotheses against the generated public reference."""
import copy,json,sys
from pathlib import Path
from tools.x602_reference import frozen,IDS,FROZEN,REV,GRADER_SHA,name_hash

BASELINE={'graph_coverage':0,'answer_coverage':0,'operational_releases':0}

def scope(refs):
    if refs['revision']!=REV or refs['frozen_sha256']!=FROZEN or refs['evaluator_source']['sha256']!=GRADER_SHA or tuple(r['scene_id'] for r in refs['references'])!=IDS:
        raise ValueError('reference scope')
    items,ps=frozen()
    for it,p,r in zip(items,ps,refs['references'],strict=True):
        if (it['task_id'],it['variant'])!=(r['task_id'],r['variant']) or r['source']['path']!='data/benchmark/main/scenes_private/'+it['scene_id']+'/ground_truth.json':
            raise ValueError('reference identity')
        if p['operational']!='HOLD' or p['proposal']['operational']!='HOLD' or p['graph_receipt'] is not None:
            raise ValueError('unexpected dispatch')
    return items,ps

def compare(refs):
    items,ps=scope(refs);rows=[]
    for it,p,r in zip(items,ps,refs['references'],strict=True):
        q=p['proposal'];ns={name_hash(n['name']) for n in q['nodes']}
        es={(name_hash(e['source']),name_hash(e['target'])) for e in q['edges']}
        g=set(map(tuple,r['edges']));v=set(r['nodes'])
        axes=p['axes']
        pred={s:{name_hash(n['name']) for n in axes if n['conceptual']==s} for s in ('observed','latent')}
        if p['answer'] is not None:
            answer={(name_hash(e['from']),name_hash(e['to'])) for e in p['answer']['edges']}
            if it['task_type']!='causal_sketch' or es!=answer:raise ValueError('answer scope')
            answer_status='correct' if answer==g else 'wrong'
        else:answer_status='hold'
        rows.append(dict(scene_id=it['scene_id'],task_id=it['task_id'],nodes_exact=ns==v,directed_exact=es==g,
            edges_proposed=len(es),edges_reference=len(g),edges_matched=len(es&g),
            observed_exact=None if r['observed'] is None else pred['observed']==set(r['observed']),
            latent_exact=None if r['latent'] is None else pred['latent']==set(r['latent']),
            query_exact=None if r['query'] is None else list(map(name_hash,q['query']))==r['query'],
            measured_main=sum(a['measured']=='main' for a in axes),measured_calibration_only=sum(a['measured']=='calibration_only' for a in axes),
            measured_reference_available=False,publisher_identifiable=r['identifiable'],answer_status=answer_status,operational='HOLD'))
    return dict(rows=rows,all_hold_baseline=BASELINE)

def verify(refs,claimed):
    try:
        items,ps=scope(refs)
        if set(claimed)!={'rows','all_hold_baseline'} or claimed['all_hold_baseline']!=BASELINE or len(claimed['rows'])!=len(IDS):return False
        for it,p,r,c in zip(items,ps,refs['references'],claimed['rows'],strict=True):
            q=p['proposal'];a=[(name_hash(e['source']),name_hash(e['target'])) for e in q['edges']];b=list(map(tuple,r['edges']))
            ax={n['name']:n for n in p['axes']}
            if len(ax)!=len(q['nodes']) or any(ax[n['name']]['conceptual']!=n['conceptual'] for n in q['nodes']):return False
            pred_answer=p['answer']
            status='hold'
            if pred_answer is not None:
                if set(pred_answer)!={'edges'} or it['task_type']!='causal_sketch':return False
                pairs=[(name_hash(e['from']),name_hash(e['to'])) for e in pred_answer['edges']]
                if sorted(pairs)!=sorted(a):return False
                status='correct' if sorted(pairs)==sorted(b) else 'wrong'
            expected=dict(scene_id=it['scene_id'],task_id=it['task_id'],
                nodes_exact=sorted(name_hash(n['name']) for n in q['nodes'])==sorted(r['nodes']),directed_exact=sorted(a)==sorted(b),
                edges_proposed=len(a),edges_reference=len(b),edges_matched=sum(e in b for e in a),
                observed_exact=None if r['observed'] is None else sorted(name_hash(n) for n,v in ax.items() if v['conceptual']=='observed')==sorted(r['observed']),
                latent_exact=None if r['latent'] is None else sorted(name_hash(n) for n,v in ax.items() if v['conceptual']=='latent')==sorted(r['latent']),
                query_exact=None if r['query'] is None else list(map(name_hash,q['query']))==r['query'],
                measured_main=len([v for v in ax.values() if v['measured']=='main']),
                measured_calibration_only=len([v for v in ax.values() if v['measured']=='calibration_only']),
                measured_reference_available=False,publisher_identifiable=r['identifiable'],answer_status=status,operational='HOLD')
            if json.dumps(c,sort_keys=True)!=json.dumps(expected,sort_keys=True):return False
        return True
    except (KeyError,TypeError,ValueError):return False

def audit(refs):
    out=compare(refs)
    if not verify(refs,out):raise ValueError('independent comparison mismatch')
    rejected=0
    for key,value in [('scene_id','unrelated'),('task_id','other'),('nodes_exact','yes'),('directed_exact','yes'),('edges_matched',-1),('observed_exact','yes'),('latent_exact','yes'),('measured_main',-1),('measured_calibration_only',-1),('measured_reference_available',True),('operational','RELEASE'),('answer_status','accepted')]:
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
