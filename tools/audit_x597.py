"""Independent reference projection and result audit. No upstream code execution."""
import copy,hashlib,json,sys
from pathlib import Path
from tools.x597_reference import SCENES,FROZEN,REV,GRADER_SHA,X596
def digest(b):return hashlib.sha256(b).hexdigest()
def chk(v,msg):
    if not v:raise ValueError(msg)
def norm(s):return ' '.join(s.strip().strip("\"'").lower().split()).strip(" .,:;")
def expected(task,a,r):
    if a is None or a=={}:return 'hold',0
    if not isinstance(a,dict):return 'invalid',0
    key={'identification__n_valid_adjustment_sets':'n','identification__all_minimal_adjustment_sets':'adjustment_sets','causal_sketch__skeleton_edges':'skeleton_edges'}[task]
    if list(a)!=[key]:return 'invalid',0
    v=a[key]
    if key=='skeleton_edges':
        if not isinstance(v,list):return 'invalid',0
        edges=[]
        for x in v:
            if not isinstance(x,dict) or sorted(x)!=['a','b'] or not isinstance(x['a'],str) or not isinstance(x['b'],str):return 'invalid',0
            e=tuple(sorted((norm(x['a']),norm(x['b']))))
            if e[0]!=e[1]:edges.append(e)
        answer=sorted(set(edges));gold=sorted(set(tuple(sorted((norm(x),norm(y)))) for x,y in r['edges'] if norm(x)!=norm(y)))
    else:
        sent=v in ('non_id','no_backdoor') if isinstance(v,str) else False
        if not sent:
            if key=='n':
                if type(v)!=int or v<0:return 'invalid',0
            elif not isinstance(v,list) or any(not isinstance(x,list) or any(type(n)!=str for n in x) for x in v):return 'invalid',0
        label=v if sent else 'no_backdoor' if key=='n' and v==0 else 'set'
        wanted='set' if r['valid_sets'] else 'no_backdoor' if r['identifiable'] else 'non_id'
        if label!=wanted:return 'wrong',0
        if wanted!='set':return 'correct',1
        if key=='n':return ('correct',1) if v==len(r['valid_sets']) else ('wrong',0)
        gold_all=[tuple(sorted(set(norm(x) for x in s))) for s in r['valid_sets']]
        minlen=min(len(x) for x in gold_all)
        gold=sorted(set(x for x in gold_all if len(x)==minlen))
        answer=sorted(set(tuple(sorted(set(norm(x) for x in s))) for s in v))
    same=answer==gold
    overlap=sum(x in gold for x in answer)
    score=2*overlap/(len(answer)+len(gold)) if answer or gold else 1
    return ('correct' if same else 'wrong'),score
def check(ref,res,raw=None):
    chk(ref['revision']==REV and ref['frozen_sha256']==FROZEN,'frozen binding')
    fs={}
    for path,h in FROZEN.items():
        b=(X596/path).read_bytes();chk(digest(b)==h,'artifact digest');fs[path]=json.loads(b)
    ri={x['scene_id']:x for x in ref['references']}
    chk(len(ref['references'])==5 and tuple(ri)==SCENES,'reference scope')
    receipts=[ref['evaluator_source']]+[x['source'] for x in ref['references']]
    chk(receipts[0]['path']=='causalds/grader.py' and receipts[0]['sha256']==GRADER_SHA,'grader')
    if raw is not None:
        tree=json.loads((raw/'tree.json').read_text());chk(not tree['truncated'],'tree')
        idx={x['path']:x for x in tree['tree']}
        for rc in receipts:
            path=rc['path'];b=(raw/(digest(path.encode())+'.blob')).read_bytes()
            sha1=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
            chk(rc['bytes']==len(b)==idx[path]['size'] and rc['blob_sha1']==sha1==idx[path]['sha'] and rc['sha256']==digest(b),'receipt')
        for sid,x in ri.items():
            path=x['source']['path'];chk(path==f'data/benchmark/main/scenes_private/{sid}/ground_truth.json','reference path')
            v=json.loads((raw/(digest(path.encode())+'.blob')).read_bytes());g=v['graph']
            chk(x['nodes']==g['nodes_named'] and x['edges']==[e[:2] for e in g['edges_named']],'graph projection')
            if x['task_id'].startswith('identification__'):
                c=v['causal'];i=c.get('identification_named') or c['identification']
                chk(x['identifiable'] is i['identifiable'] and x['valid_sets']==(c.get('valid_backdoor_sets_named') or []),'identification projection')
    p={(x['depth'],x['scene_id']):x for x in fs['proposals.json']['rows']}
    t={x['scene_id']:x for x in fs['typed.json']['rows']}
    rows={(x['scene_id'],x['arm']):x for x in res['rows']}
    arms=['dory1','dory2','typed','all_hold']
    chk(len(res['rows'])==len(rows)==20 and set(rows)=={(s,a) for s in SCENES for a in arms},'rows')
    graph={x['scene_id']:x for x in res['graphs']}
    chk(len(res['graphs'])==len(graph)==5 and set(graph)==set(SCENES),'graphs')
    for item in fs['inputs.json']['items']:
        sid=item['scene_id'];r=ri[sid]
        chk(r['task_id']==item['task_id'] and r['variant']==item['variant'],'task binding')
        x=graph[sid];g=sorted(set((norm(a),norm(b)) for a,b in r['edges']));v=sorted(set((norm(e['source']),norm(e['target'])) for e in t[sid]['edges']))
        chk(x['nodes_exact']==(sorted(map(norm,r['nodes']))==sorted(map(norm,t[sid]['nodes']))) and x['directed_exact']==(g==v) and x['matched_edges']==sum(e in g for e in v) and x['reference_edges']==len(g),'graph counts')
        chk(x['missing']==[list(e) for e in g if e not in v] and x['extra']==[list(e) for e in v if e not in g] and x['operational']==t[sid]['operational'],'graph details')
        for arm,a,stop in [('dory1',p[1,sid]['proposal'],p[1,sid]['stop']),('dory2',p[2,sid]['proposal'],p[2,sid]['stop']),('typed',t[sid]['proposal'],'authored'),('all_hold',None,'control')]:
            want=expected(r['task_id'],a,r);x=rows[sid,arm]
            chk((x['status'],x['score'])==want and x['stop']==stop and x['task_id']==r['task_id'] and x['conceptual_only'] is True,'grade')
    for arm in arms:
        rr=[rows[s,arm] for s in SCENES];x=res['summary'][arm]
        for k in ('correct','wrong','invalid','hold'):chk(x[k]==sum(q['status']==k for q in rr),'summary')
        chk(x['mean_score']==sum(q['score'] for q in rr)/5 and x['missing']==sum(q['stop']=='not_completed' for q in rr),'summary coverage')
        proc=next((q for q in fs['proposals.json']['processes'] if arm=='dory'+str(q['depth'])),None)
        chk(x['cpu_s']==(proc['cpu_s'] if proc else None) and x['wall_s']==(proc['wall_s'] if proc else None) and x['cpu_per_correct']==(proc['cpu_s']/x['correct'] if proc and x['correct'] else None),'resources')
    return dict(rows=20,reference_receipts=6,typed_graphs=5,source_projection_checked=raw is not None)
def audit(ref,res,raw=None):
    r=check(ref,res,raw);reject=[]
    for name in ('missing_row','wrong_score','wrong_status','wrong_task','changed_graph_count','wrong_summary','wrong_cost','wrong_frozen_hash','wrong_reference_scope'):
        a,b=copy.deepcopy(ref),copy.deepcopy(res)
        if name=='missing_row':b['rows'].pop()
        elif name=='wrong_score':b['rows'][0]['score']=1-b['rows'][0]['score']
        elif name=='wrong_status':b['rows'][0]['status']='invented'
        elif name=='wrong_task':b['rows'][0]['task_id']='other'
        elif name=='changed_graph_count':b['graphs'][0]['matched_edges']+=1
        elif name=='wrong_summary':b['summary']['typed']['correct']+=1
        elif name=='wrong_cost':b['summary']['dory2']['cpu_s']=0
        elif name=='wrong_frozen_hash':a['frozen_sha256']['typed.json']='0'*64
        else:a['references'].pop()
        try:check(a,b,raw)
        except ValueError:reject.append(name)
    chk(len(reject)==9,'mutation escaped')
    return dict(**r,rejected=reject)
if __name__=='__main__':
    a,b=map(Path,sys.argv[1:3]);raw=Path(sys.argv[3]) if len(sys.argv)>3 else None
    print(json.dumps(audit(json.loads(a.read_text()),json.loads(b.read_text()),raw),sort_keys=True,indent=2))
