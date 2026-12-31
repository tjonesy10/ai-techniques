"""Evaluator-only immutable public benchmark extraction. No upstream execution."""
import json,sys,urllib.request
from pathlib import Path
from tools.x591_causalds import NoRedirect,strict_json
from tools.x594_reference import REV,receipt,sha
from tools.x597_reference import GRADER,GRADER_SHA
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'runs/X601-dev-001'
FROZEN={'manifest.json':'e8bad280046c4d239d32c8aa51c1d618e1046646b943895c6232f3bfed5c8697',
        'bindings.json':'b4b145e073c4379d719debcf6d9be7c428f4fd5af7cf86dcf48a35f2525d8739'}
IDS=('scene_000019','scene_000283','scene_000391')
def frozen():
    values={}
    for path,h in FROZEN.items():
        raw=(BASE/path).read_bytes()
        if sha(raw)!=h:raise ValueError('frozen identity')
        values[path]=strict_json(raw)
    items=[x for x in values['manifest.json']['items'] if x['admitted']]
    proposals=values['bindings.json']['rows']
    if tuple(x['scene_id'] for x in items)!=IDS or tuple(x['scene_id'] for x in proposals)!=IDS:raise ValueError('cohort')
    if any(x['input_sha256']!=p['source_sha256'] or x['contract_sha256']!=p['contract_sha256'] for x,p in zip(items,proposals,strict=True)):raise ValueError('contract mismatch')
    return items,proposals

def name_hash(name):return sha(name.encode("utf-8"))
def named_list(x):
    return isinstance(x,list) and all(type(v) is str for v in x) and len(set(x))==len(x)
def project(gt,item,rc):
    g=gt['graph'];nodes=g['nodes_named'];edges=[list(e[:2]) for e in g['edges_named']]
    if not named_list(nodes) or any(len(e)!=2 or not set(e)<=set(nodes) for e in edges) or len({tuple(e) for e in edges})!=len(edges):raise ValueError('reference graph')
    r=dict(scene_id=item['scene_id'],task_id=item['task_id'],variant=item['variant'],source=rc,nodes=nodes,edges=edges,
           observed=None,latent=None,query=None,valid_sets=None,identifiable=None)
    # Only literal, named declarations qualify; never infer observability from adjustment sets.
    for field,keys in [('observed',('observed_nodes_named','observed_vars_named','observed_named')),('latent',('latent_nodes_named','latent_vars_named','latent_named'))]:
        vals=[obj[k] for obj in (g,gt.get('causal',{})) for k in keys if k in obj and named_list(obj[k]) and set(obj[k])<=set(nodes)]
        if vals and all(set(x)==set(vals[0]) for x in vals):r[field]=vals[0]
    c=gt.get('causal',{})
    if item['task_type']=='identification':
        ident=c.get('identification_named') or c.get('identification')
        if not isinstance(ident,dict) or type(ident.get('identifiable')) is not bool:raise ValueError('identification schema')
        r['identifiable']=ident['identifiable']
        valid=c.get('valid_backdoor_sets_named')
        if valid is not None:
            if not isinstance(valid,list) or any(not named_list(v) or not set(v)<=set(nodes) for v in valid):raise ValueError('set schema')
            r['valid_sets']=valid
        for obj in (ident,c):
            q=[obj.get('treatment_named'),obj.get('outcome_named')]
            if all(type(n) is str and n in nodes for n in q):r['query']=q;break
    elif item['task_type']=='counterfactual_identification':
        obj=gt.get('counterfactual_identification',{}).get(item['task_id'].split('__')[-1],{})
        if type(obj.get('identifiable')) is bool:r['identifiable']=obj['identifiable']
        q=obj.get('query')
        if isinstance(q,dict):
            names=[q.get('treatment'),q.get('outcome')]
            if all(type(n) is str and n in nodes for n in names):r['query']=names
    # Keep only exact identity digests of benchmark variables, not raw reference mechanisms.
    for field in ('nodes','observed','latent','query'):
        if r[field] is not None:r[field]=[name_hash(n) for n in r[field]]
    r['edges']=[[name_hash(n) for n in e] for e in r['edges']]
    if r['valid_sets'] is not None:r['valid_sets']=[[name_hash(n) for n in s] for s in r['valid_sets']]
    return r

def acquire(folder):
    items,_=frozen();folder.mkdir(parents=True,exist_ok=True)
    def get(url,limit):
        with urllib.request.build_opener(NoRedirect()).open(url,timeout=30) as f:
            if f.geturl()!=url:raise ValueError('redirect')
            return f.read(limit)
    treefile=folder/'tree.json'
    if not treefile.exists():treefile.write_bytes(get('https://api.github.com/repos/andleb/CausalDS/git/trees/'+REV+'?recursive=1',20_000_000))
    tree=strict_json(treefile.read_bytes())
    if tree['sha']!=REV or tree['truncated']:raise ValueError('tree identity')
    index={x['path']:x for x in tree['tree'] if x['type']=='blob'}
    def load(path):
        dest=folder/(sha(path.encode())+'.blob')
        if not dest.exists():
            raw=get('https://raw.githubusercontent.com/andleb/CausalDS/'+REV+'/'+path,index[path]['size']+1)
            receipt(path,raw,index);dest.write_bytes(raw)
        raw=dest.read_bytes();return raw,receipt(path,raw,index)
    grader,gr=load(GRADER)
    if sha(grader)!=GRADER_SHA:raise ValueError('grader identity')
    refs=[]
    for item in items:
        raw,rc=load('data/benchmark/main/scenes_private/'+item['scene_id']+'/ground_truth.json')
        refs.append(project(strict_json(raw),item,rc))
    return dict(revision=REV,frozen_sha256=FROZEN,evaluator_source=gr,references=refs)
if __name__=='__main__':
    print(json.dumps(acquire(Path(sys.argv[1])),sort_keys=True,indent=2))
