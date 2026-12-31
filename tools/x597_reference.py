"""Project only selected evaluator fields from immutable public CausalDS sources."""
import hashlib,json,sys,urllib.request
from pathlib import Path
from tools.x591_causalds import NoRedirect,strict_json
from tools.x594_reference import REV,receipt
ROOT=Path(__file__).resolve().parents[1]
X596=ROOT/'runs/X596-dev-001'
FROZEN={'proposals.json':'0154517d111be8b79d2196efc2047a6f3dac0761837ff12866a6c04eaaff3ffd','typed.json':'366dc31192ef76c147e5812e18efbded80dca5a460acd8756cb27f3256886e82','inputs.json':'1591d690de4f1fb7cbb352518ffb72499b657d90b4a705918a116b576d1ebd71'}
SCENES=('scene_000867','scene_000114','scene_000998','scene_000977','scene_000750')
GRADER='causalds/grader.py'
GRADER_SHA='b36f36413dd4185530dce45dbe9327dc385aeb3ab79fa9d3aa34b1f9a145e75c'
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return strict_json(p.read_bytes())
def frozen():
    result={}
    for file,d in FROZEN.items():
        b=(X596/file).read_bytes()
        if sha(b)!=d:raise ValueError('frozen input identity')
        result[file]=strict_json(b)
    if tuple(x['scene_id'] for x in result['inputs.json']['items'])!=SCENES:raise ValueError('scene scope')
    return result
def acquire(folder):
    fixed=frozen();folder.mkdir(parents=True,exist_ok=True)
    treefile=folder/'tree.json'
    def get(url,limit=None):
        with urllib.request.build_opener(NoRedirect()).open(url,timeout=30) as f:
            if f.geturl()!=url:raise ValueError('redirect')
            return f.read() if limit is None else f.read(limit)
    if not treefile.exists():treefile.write_bytes(get('https://api.github.com/repos/andleb/CausalDS/git/trees/'+REV+'?recursive=1'))
    tree=read(treefile)
    if not tree.get('tree'):raise ValueError('tree')
    if tree['truncated']:raise ValueError('truncated')
    index={x['path']:x for x in tree['tree']}
    def load(path):
        target=folder/(sha(path.encode())+'.blob')
        if not target.exists():
            raw=get('https://raw.githubusercontent.com/andleb/CausalDS/'+REV+'/'+path,index[path]['size']+1)
            receipt(path,raw,index);target.write_bytes(raw)
        raw=target.read_bytes();return raw,receipt(path,raw,index)
    grader,gr=load(GRADER)
    if sha(grader)!=GRADER_SHA:raise ValueError('grader identity')
    refs=[]
    for item in fixed['inputs.json']['items']:
        sid=item['scene_id'];path=f'data/benchmark/main/scenes_private/{sid}/ground_truth.json'
        raw,rc=load(path);gt=strict_json(raw);g=gt['graph']
        ref=dict(scene_id=sid,task_id=item['task_id'],variant=item['variant'],source=rc,nodes=g['nodes_named'],edges=[list(e[:2]) for e in g['edges_named']])
        if item['task_id'].startswith('identification__'):
            c=gt['causal'];ident=c.get('identification_named') or c.get('identification')
            valid=c.get('valid_backdoor_sets_named') or []
            if type(ident['identifiable']) is not bool or not isinstance(valid,list) or any(not isinstance(v,list) or not all(isinstance(s,str) for s in v) for v in valid):raise ValueError('reference categories')
            ref.update(identifiable=ident['identifiable'],valid_sets=valid)
        refs.append(ref)
    return dict(revision=REV,frozen_sha256=FROZEN,evaluator_source=gr,references=refs)
if __name__=='__main__':
    print(json.dumps(acquire(Path(sys.argv[1])),sort_keys=True,indent=2))
