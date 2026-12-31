"""Independent source-receipt and model-input boundary audit (no labels)."""
import copy,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REV='b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2'
PREFIX='data/benchmark/main/'
FIELDS={'story','schema','prompt','response_schema','inputs'}
CONTRACT=('rung','task_type','output_variant','outcome_type','input_mode','output_type','is_symbolic','prompt','response_schema','inputs','scoring_key')
def h(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()
def require(test,reason):
    if not test:raise ValueError(reason)
def check(m,tree,folder):
    prior=json.loads((ROOT/'runs/X591-dev-001/manifest.json').read_bytes())
    eligible=[x['ids'][0] for x in prior['groups'] if x['cohort']=='unassigned' and len(x['ids'])==1]
    ids=sorted(eligible,key=lambda x:h(('X595-fresh-symbolic:'+x).encode()))[:12]
    require(tree['sha']==m['revision']==REV and not tree['truncated'],'revision')
    require(m['prior_sha256']==h((ROOT/'runs/X591-dev-001/manifest.json').read_bytes()) and m['whole_exam_transport_exposure'] is True,'prior or disclosure')
    items=m['items'];require([t['scene_id'] for t in items]==ids,'cohort order')
    variants={}
    for r in prior['rows']:
        p=r['path'].split('/')
        if len(p)==8 and p[:4]==['data','benchmark','main','scenes'] and p[4] in ids and p[-1]=='schema.json':variants[p[4]]=p[6]
    expected={PREFIX+'exam.json'}
    for s in ids:
        b=PREFIX+'scenes/'+s+'/'
        expected.add(b+'story.md')
        expected.update(b+'variants/'+variants[s]+'/'+f for f in ('schema.json','tasks.json'))
    receipts=m['receipts'];require(len(expected)==len(receipts)==37 and {r['path'] for r in receipts}==expected,'source allowlist')
    metadata={x['path']:x for x in tree['tree'] if x['type']=='blob'};raw={}
    for r in receipts:
        path=r['path'];data=(folder/(h(path.encode())+'.blob')).read_bytes();g=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        require(r['size']==len(data)==metadata[path]['size'] and g==r['git_blob']==metadata[path]['sha'] and h(data)==r['sha256'],'source digest')
        raw[path]=data
    exam=json.loads(raw[PREFIX+'exam.json'])['items']
    count=0
    for t in items:
        s=t['scene_id'];v=variants[s];require(v==t['variant'],'variant substitution')
        p=PREFIX+'scenes/'+s+'/';b=p+'variants/'+v+'/'
        a=[e for e in exam if e['scene_id']==s]
        q=json.loads(raw[b+'tasks.json'])
        candidates=[i for i in q['tasks'] if i['task_id']==t['task_id']]
        require(len(a)==len(candidates)==1 and a[0]['task_id']==t['task_id'] and q['scene_id']==s and q['observation_variant']==v==a[0]['observation_variant'],'task identity')
        e=a[0];c=candidates[0]
        require(all(e[k]==c[k] for k in CONTRACT) and h(canonical({k:e[k] for k in CONTRACT}))==t['contract_sha256'],'task contract')
        require(all(t[k]==e[k] for k in ('task_type','input_mode','output_type','output_variant')),'task metadata')
        good=e['task_type'] in ('identification','causal_sketch','counterfactual_identification') and e['input_mode']=='symbolic'
        require(t['admitted'] is good,'eligibility')
        if good:
            expected_input={'story':raw[p+'story.md'].decode(),'schema':json.loads(raw[b+'schema.json']),'prompt':e['prompt'],'response_schema':e['response_schema'],'inputs':e['inputs']}
            actual=(folder/(s+'.input.json')).read_bytes()
            require(set(json.loads(actual))==FIELDS and t['input_fields']==sorted(FIELDS),'input fields')
            require(actual==canonical(expected_input) and h(actual)==t['input_sha256'] and len(actual)==t['input_bytes'],'projected input')
            count+=1
        else:require(not any(k.startswith('input_') and k!='input_mode' for k in t) and not (folder/(s+'.input.json')).exists(),'excluded input')
    require(count>0,'nonempty')
    return dict(scenes=len(items),source_receipts=len(receipts),graph_inputs=count,excluded=len(items)-count,exact_contracts=len(items))
def audit(m,tree,folder):
    result=check(m,tree,folder)
    good=next(i for i,r in enumerate(m['items']) if r['admitted'])
    def setf(x,i,key,value):x['items'][i][key]=value
    mutations=[lambda x:x['items'].reverse(),lambda x:x['receipts'][0].update(path=PREFIX+'scenes_private/scene_000628/ground_truth.json'),lambda x:x['receipts'][0].update(sha256='0'*64),lambda x:setf(x,good,'contract_sha256','0'*64),lambda x:setf(x,good,'input_fields',['scoring_key']),lambda x:setf(x,good,'input_sha256','0'*64),lambda x:setf(x,good,'admitted',False),lambda x:x.update(whole_exam_transport_exposure=False)]
    rejected=0
    for mut in mutations:
        x=copy.deepcopy(m);mut(x)
        try:check(x,tree,folder)
        except (ValueError,KeyError,IndexError):rejected+=1
    require(rejected==len(mutations),'mutation escaped')
    return dict(**result,mutations_rejected=rejected,gates=[True]*6)
if __name__=='__main__':
    m,t,folder,out=map(Path,sys.argv[1:])
    out.write_text(json.dumps(audit(json.loads(m.read_bytes()),json.loads(t.read_bytes()),folder),sort_keys=True,indent=2)+'\n')
