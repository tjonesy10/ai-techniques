"""Source-only acquisition for the frozen X603 cohort, no evaluator labels."""
import copy,json,sys,urllib.request,time
from pathlib import Path
from tools.x591_causalds import REV,MAIN,NoRedirect,strict_json
from tools.x592_contracts import EXAM,FIELDS,digest,verify
from tools.x601_inputs import sha,encode
from tools.x603_select import acquire as select_acquire,verify_selection
ROOT=Path(__file__).resolve().parents[1]
SELECTION=ROOT/'runs/X603-dev-001/selection.json'
SELECTION_SHA='5e877fcedbbca5c5322bddbe2dffed6cc6cb91c2c5f3befab09aeb70eaecab20'

def admitted(tree,exam,claim):
    # The X603 verifier uses integer ledger keys; JSON object keys are strings.
    canonical=copy.deepcopy(claim)
    canonical['prior_hashes']={int(k):v for k,v in claim['prior_hashes'].items()}
    if tree['sha']!=REV or tree['truncated'] or not verify_selection(tree,exam,canonical):raise ValueError('selection evidence')
    selected=claim['selected'];paths={EXAM}
    for row in selected:
        prefix=MAIN+row['scene_id'];variant=row['observation_variant']
        paths.update((prefix+'/story.md',prefix+'/variants/'+variant+'/schema.json',prefix+'/variants/'+variant+'/tasks.json'))
    indexed={r['path']:r for r in tree['tree'] if r['type']=='blob' and r['path'] in paths}
    if len(selected)!=4 or len(paths)!=13 or set(indexed)!=paths:raise ValueError('scope')
    return indexed

def project(tree,raw,claim,folder=None):
    index=admitted(tree,raw[EXAM],claim)
    if set(raw)!=set(index):raise ValueError('raw scope')
    receipts=[verify(index[k],v) for k,v in sorted(raw.items())]
    exam=strict_json(raw[EXAM]);items=[]
    for row in claim['selected']:
        sid=row['scene_id'];v=row['observation_variant'];prefix=MAIN+sid;path=prefix+'/variants/'+v
        public=strict_json(raw[path+'/tasks.json'])
        x=[x for x in exam['items'] if x['scene_id']==sid]
        matches=[t for t in public['tasks'] if t['task_id']==row['task_id']]
        if len(x)!=1 or len(matches)!=1 or public['scene_id']!=sid or public['observation_variant']!=v:raise ValueError('task identity')
        x=x[0];t=matches[0]
        if any(x.get(k)!=val for k,val in row.items()) or any(k not in x or k not in t or x[k]!=t[k] for k in FIELDS):raise ValueError('contract mismatch')
        inp=dict(story=raw[prefix+'/story.md'].decode('utf-8'),schema=strict_json(raw[path+'/schema.json']),prompt=t['prompt'],response_schema=t['response_schema'],inputs=t['inputs'])
        b=encode(inp);item=dict(scene_id=sid,variant=v,task_id=t['task_id'],task_type=t['task_type'],input_mode=t['input_mode'],output_type=t['output_type'],output_variant=t['output_variant'],contract_sha256=digest({k:t[k] for k in FIELDS}),admitted=True,input_sha256=sha(b),input_bytes=len(b),input_fields=sorted(inp))
        items.append(item)
        if folder is not None:(folder/(sid+'.input.json')).write_bytes(b)
    return dict(revision=REV,selection_sha256=SELECTION_SHA,receipts=receipts,items=items,whole_exam_transport_exposure=True,reference_access=False,source_semantics_scored=False)

def run(folder):
    b=SELECTION.read_bytes()
    if sha(b)!=SELECTION_SHA:raise ValueError('selection hash')
    claim=strict_json(b);select_acquire(folder)
    tree=strict_json((folder/'tree.json').read_bytes());exam=(folder/'exam.json').read_bytes()
    index=admitted(tree,exam,claim);raw={EXAM:exam}
    for path,row in sorted(index.items()):
        if path==EXAM:continue
        dest=folder/(sha(path.encode())+'.blob')
        if dest.exists():data=dest.read_bytes()
        else:
            url='https://raw.githubusercontent.com/andleb/CausalDS/'+REV+'/'+path
            with urllib.request.build_opener(NoRedirect()).open(url,timeout=20) as f:
                if f.geturl()!=url:raise ValueError('redirect')
                data=f.read(row['size']+1)
            verify(row,data);dest.write_bytes(data)
        verify(row,data);raw[path]=data
    manifest=project(tree,raw,claim,folder)
    attempts=[]
    for path in sorted(raw):
        mutant=dict(raw);mutant[path]=raw[path]+b'\n';attempts.append((mutant,claim))
    mutant=dict(raw);mutant['not-admitted']=b'';attempts.append((mutant,claim))
    mutant_claim=copy.deepcopy(claim);mutant_claim['selected'].reverse();attempts.append((raw,mutant_claim))
    denied=0
    for r,c in attempts:
        try:project(tree,r,c)
        except ValueError:denied+=1
        else:raise AssertionError('accepted invalid acquisition')
    return dict(**manifest,mutations_rejected=denied)
if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,indent=2))
