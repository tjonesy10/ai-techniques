"""Acquire only frozen evaluator material; publish opaque reference digests."""
import json,sys,urllib.request
from pathlib import Path
from tools.x602_reference import project
from tools.x594_reference import REV,receipt,sha
from tools.x597_reference import GRADER,GRADER_SHA
from tools.x591_causalds import NoRedirect,strict_json
ROOT=Path(__file__).resolve().parents[1]
FROZEN={'runs/X604-dev-001/manifest.json':'d7f5bd829df38bd95cd2d6a9ddc665346b178db83e3db9162f4727b9a5e3015a','runs/X605-dev-001/bindings.json':'99c556e98c1b319b43ddfcae9272ef9f53fbdd39d0c7734454b9ca1eda46cf22'}
IDS=('scene_000372','scene_000741','scene_000202','scene_000511')
def frozen():
    vals=[]
    for p,h in FROZEN.items():
        b=(ROOT/p).read_bytes()
        if sha(b)!=h:raise ValueError('frozen identity')
        vals.append(strict_json(b))
    m,b=vals
    items=m['items'];rows=b['rows']
    if b['manifest_sha256']!=next(iter(FROZEN.values())) or not b['all_hold'] or b['reference_access'] or tuple(x['scene_id'] for x in items)!=IDS or tuple(x['scene_id'] for x in rows)!=IDS:raise ValueError('scope')
    if any(not i['admitted'] or i['input_sha256']!=p['source_sha256'] or i['contract_sha256']!=p['contract_sha256'] or p['operational']!='HOLD' or p['proposal']['operational']!='HOLD' or p['graph_receipt']['operational']!='HOLD' for i,p in zip(items,rows,strict=True)):raise ValueError('binding')
    return items,rows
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
