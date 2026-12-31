"""Freeze public source-only model inputs, without references or model execution."""
import hashlib,json,sys,urllib.request
from pathlib import Path
from tools.x591_causalds import REV,MAIN,NoRedirect,strict_json,project,split
from tools.x592_contracts import EXAM,FIELDS,GRAPH,digest,verify
from tools.x595_fresh_symbolic import IDS as PRIOR_IDS
from tools.x599_inputs import IDS as IDS599
ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/'runs/X591-dev-001/manifest.json'
MANIFEST_SHA='78ea7bde4881acb044cbef34085b0b8dce680435083d9c346f6361a9cc2502c7'
IDS=tuple('scene_'+s for s in ('000019','000283','000268','000860','000298','000391','000637','000223'))
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(o):return json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def select(tree):
    prior=MANIFEST.read_bytes()
    if sha(prior)!=MANIFEST_SHA:raise ValueError('prior manifest identity')
    m=strict_json(prior)
    rows=project(tree)
    if m['rows']!=rows or m['groups']!=split(rows):raise ValueError('prior metadata mismatch')
    ids=[g['ids'][0] for g in m['groups'] if g['cohort']=='unassigned' and len(g['ids'])==1]
    prior595=(ROOT/'runs/X595-dev-001/manifest.json').read_bytes()
    if sha(prior595)!='ca96eb72bd20e911f11ff31e496ce9b218c49cf2cb0ca6c863b724064eed151c':raise ValueError('X595 identity')
    if set(PRIOR_IDS)!={x['scene_id'] for x in strict_json(prior595)['items']}:raise ValueError('X595 membership')
    prior599=(ROOT/'runs/X599-dev-001/manifest.json').read_bytes()
    if sha(prior599)!='90f6b5989e56609999c57d41537ec9f327ddd7d3f9559d9f11c5e854a678f6d1':raise ValueError('X599 identity')
    if set(IDS599)!={x['scene_id'] for x in strict_json(prior599)['items']}:raise ValueError('X599 membership')
    ids=sorted(set(ids)-set(PRIOR_IDS)-set(IDS599),key=lambda s:sha(('X601-dual-axis:'+s).encode()))[:8]
    if tuple(ids)!=IDS:raise ValueError('frozen IDs')
    variants={}
    for row in rows:
        path=row['path']
        if path.startswith(MAIN) and path.split('/')[4] in ids and path.endswith('/schema.json'):
            sid=path.split('/')[4]
            if sid in variants:raise ValueError('multiple variants')
            variants[sid]=path.split('/')[6]
    if set(variants)!=set(ids):raise ValueError('missing variant')
    paths={EXAM}
    for s,v in variants.items():
        paths.update({MAIN+s+'/story.md',MAIN+s+'/variants/'+v+'/schema.json',MAIN+s+'/variants/'+v+'/tasks.json'})
    selected={r['path']:r for r in tree['tree'] if r['type']=='blob' and r['path'] in paths}
    if set(selected)!=paths or len(paths)!=25:raise ValueError('source scope')
    return variants,selected
def acquire(tree,folder):
    variants,selected=select(tree)
    folder.mkdir(parents=True,exist_ok=True)
    raw={};receipts=[]
    for path,row in sorted(selected.items()):
        dest=folder/(sha(path.encode())+'.blob')
        if dest.exists():data=dest.read_bytes()
        else:
            url='https://raw.githubusercontent.com/andleb/CausalDS/'+REV+'/'+path
            with urllib.request.build_opener(NoRedirect()).open(url,timeout=20) as f:
                if f.geturl()!=url:raise ValueError('redirect')
                data=f.read(row['size']+1)
            verify(row,data);dest.write_bytes(data)
        receipts.append(verify(row,data));raw[path]=data
    return raw,receipts,variants
def project_inputs(raw,receipts,variants,folder):
    exam=strict_json(raw[EXAM])
    items=[]
    for sid in IDS:
        variant=variants[sid]; base=MAIN+sid+'/variants/'+variant
        public=strict_json(raw[base+'/tasks.json'])
        matches=[x for x in exam['items'] if x['scene_id']==sid]
        if len(matches)!=1 or public['scene_id']!=sid or public['observation_variant']!=variant:raise ValueError('scene scope')
        x=matches[0]; ts=[t for t in public['tasks'] if t['task_id']==x['task_id']]
        if len(ts)!=1 or x['observation_variant']!=variant or any(k not in x or k not in ts[0] or x[k]!=ts[0][k] for k in FIELDS):raise ValueError('task disagreement')
        t=ts[0]; admitted=t['task_type'] in GRAPH and t['input_mode']=='symbolic'
        row=dict(scene_id=sid,variant=variant,task_id=t['task_id'],task_type=t['task_type'],input_mode=t['input_mode'],output_type=t['output_type'],output_variant=t['output_variant'],contract_sha256=digest({k:t[k] for k in FIELDS}),admitted=admitted)
        if admitted:
            o=dict(story=raw[MAIN+sid+'/story.md'].decode('utf-8'),schema=strict_json(raw[base+'/schema.json']),prompt=t['prompt'],response_schema=t['response_schema'],inputs=t['inputs'])
            serialized=encode(o)
            row.update(input_sha256=sha(serialized),input_bytes=len(serialized),input_fields=sorted(o))
            (folder/(sid+'.input.json')).write_bytes(serialized)
        items.append(row)
    return dict(revision=REV,prior_sha256=MANIFEST_SHA,whole_exam_transport_exposure=True,receipts=receipts,items=items)
def run(tree,folder):
    raw,receipts,variants=acquire(tree,folder)
    return project_inputs(raw,receipts,variants,folder)
if __name__=='__main__':
    tree,folder,out=map(Path,sys.argv[1:])
    out.write_text(json.dumps(run(strict_json(tree.read_bytes()),folder),sort_keys=True,indent=2)+'\n')
