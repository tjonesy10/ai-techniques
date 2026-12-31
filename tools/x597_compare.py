"""Strict task schema acceptance + publisher conceptual metrics for fixed proposals."""
import json,re,sys
from pathlib import Path
from tools.x597_reference import frozen,SCENES,FROZEN,REV
def norm(s):
    s=s.strip().strip("\"'").strip().translate(str.maketrans("‘’“”–—","''\"\"--"))
    while True:
        t=re.sub(r"\s*[\(\[\{][^()\[\]{}]*[\)\]\}]\s*$","",s).strip()
        if t==s:break
        s=t
    return " ".join(s.split()).strip(" .,:;").lower()
def sets(rows):return {frozenset(norm(x) for x in r) for r in rows}
def skeleton(edges):return {frozenset((norm(a),norm(b))) for a,b in edges if norm(a)!=norm(b)}
def f1(a,b):return 2*len(a&b)/(len(a)+len(b)) if a or b else 1.0
def category(ref):return 'set' if ref['valid_sets'] else ('no_backdoor' if ref['identifiable'] else 'non_id')
def score(p,ref):
    if p is None or p=={}:return 'hold',0.0
    t=ref['task_id'].split('__')[1]
    if t=='skeleton_edges':
        if not isinstance(p,dict) or set(p)!={'skeleton_edges'} or not isinstance(p['skeleton_edges'],list) or any(not isinstance(e,dict) or set(e)!={'a','b'} or any(not isinstance(v,str) for v in e.values()) for e in p['skeleton_edges']):return 'invalid',0.0
        value=f1(skeleton([(x['a'],x['b']) for x in p['skeleton_edges']]),skeleton(ref['edges']))
    else:
        key='n' if t=='n_valid_adjustment_sets' else 'adjustment_sets'
        if not isinstance(p,dict) or set(p)!={key}:return 'invalid',0.0
        v=p[key]
        sentinel=isinstance(v,str) and v in ('no_backdoor','non_id')
        if key=='n' and not sentinel and not(type(v) is int and v>=0):return 'invalid',0.0
        if key!='n' and not sentinel and not(isinstance(v,list) and all(isinstance(s,list) and all(isinstance(n,str) for n in s) for s in v)):return 'invalid',0.0
        got=v if sentinel else ('no_backdoor' if key=='n' and v==0 else 'set');want=category(ref)
        if got!=want:value=0.0
        elif got!='set':value=1.0
        elif key=='n':value=float(v==len(ref['valid_sets']))
        else:
            g=sets(ref['valid_sets']);m=min(map(len,g));value=f1(sets(v),{s for s in g if len(s)==m})
    return ('correct' if value==1.0 else 'wrong'),value
def compare(refs):
    fixed=frozen();pred=fixed['proposals.json'];typed=fixed['typed.json'];items=fixed['inputs.json']['items']
    if refs['frozen_sha256']!=FROZEN or refs['revision']!=REV or [r['scene_id'] for r in refs['references']]!=list(SCENES):raise ValueError('reference boundary')
    p={(r['depth'],r['scene_id']):r for r in pred['rows']};tt={r['scene_id']:r for r in typed['rows']};rows=[];graphs=[]
    for item,r in zip(items,refs['references'],strict=True):
        sid=item['scene_id']
        if r['task_id']!=item['task_id'] or r['variant']!=item['variant']:raise ValueError('intent')
        t=tt[sid];g={(norm(a),norm(b)) for a,b in r['edges']};v={(norm(x['source']),norm(x['target'])) for x in t['edges']}
        graphs.append(dict(scene_id=sid,nodes_exact={norm(x) for x in r['nodes']}=={norm(x) for x in t['nodes']},directed_exact=g==v,missing=sorted(g-v),extra=sorted(v-g),operational=t['operational'],reference_edges=len(g),matched_edges=len(g&v)))
        for arm,ans,stop in [('dory1',p[1,sid]['proposal'],p[1,sid]['stop']),('dory2',p[2,sid]['proposal'],p[2,sid]['stop']),('typed',t['proposal'],'authored'),('all_hold',None,'control')]:
            status,val=score(ans,r)
            rows.append(dict(scene_id=sid,task_id=r['task_id'],arm=arm,status=status,score=val,stop=stop,conceptual_only=True,reference_category=category(r) if 'valid_sets' in r else 'skeleton'))
    summary={}
    for arm in ('dory1','dory2','typed','all_hold'):
        rr=[x for x in rows if x['arm']==arm];n=sum(x['status']=='correct' for x in rr);s={k:sum(x['status']==k for x in rr) for k in ('correct','wrong','invalid','hold')}
        proc=next((q for q in pred['processes'] if arm=='dory'+str(q['depth'])),None)
        summary[arm]=dict(**s,mean_score=sum(x['score'] for x in rr)/5,missing=sum(x['stop']=='not_completed' for x in rr),cpu_s=proc['cpu_s'] if proc else None,wall_s=proc['wall_s'] if proc else None,cpu_per_correct=proc['cpu_s']/n if proc and n else None)
    return dict(rows=rows,graphs=graphs,summary=summary)
if __name__=='__main__':
    print(json.dumps(compare(json.loads(Path(sys.argv[1]).read_text())),sort_keys=True,indent=2))
