"""Retrieve only evaluator-only reference fields for six frozen public proposals."""
import hashlib,json,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REV='b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2'
PROPOSALS=ROOT/'runs/X593-dev-001/proposals.json'
FROZEN='999ffc00d633209c34d882dd8c42dc6954f58aa2f44088d078dad120efc7e1d4'
SCENES={'scene_'+x for x in ['000089','000650','000681','000802','000836','000974']}
def sha(data):return hashlib.sha256(data).hexdigest()
def blob(data):return hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()
def read(path):
    with urllib.request.urlopen('https://raw.githubusercontent.com/andleb/CausalDS/'+REV+'/'+path,timeout=30) as f:
        return f.read()
def receipt(path,raw,tree):
    assert tree[path]['sha']==blob(raw) and tree[path]['size']==len(raw)
    return dict(path=path,bytes=len(raw),sha256=sha(raw),blob_sha1=blob(raw))
def acquire():
    raw=PROPOSALS.read_bytes()
    assert sha(raw)==FROZEN
    ps=json.loads(raw); assert {p['scene_id'] for p in ps}==SCENES and len(ps)==6
    with urllib.request.urlopen('https://api.github.com/repos/andleb/CausalDS/git/trees/'+REV+'?recursive=1',timeout=30) as f:
        v=json.load(f)
    assert not v['truncated']
    tree={x['path']:x for x in v['tree']}
    receipts=[]
    for path in ['causalds/grader.py','causalds/counterfactual_identification.py']:
        receipts.append(receipt(path,read(path),tree))
    refs=[]
    for p in ps:
        path=f"data/benchmark/main/scenes_private/{p['scene_id']}/ground_truth.json"
        raw=read(path); r=receipt(path,raw,tree)
        gt=json.loads(raw)
        graph=gt['graph']
        ref=dict(scene_id=p['scene_id'],task_id=p['task_id'],source=r,
                 nodes=graph['nodes_named'],edges=[list(e[:2]) for e in graph['edges_named']])
        if p['estimand']:
            kind=p['estimand']['kind']; entry=gt['counterfactual_identification'][kind]
            ref['identification']={k:entry.get(k) for k in ['estimand_kind','identifiable','query','observational_estimand']}
        refs.append(ref)
    return dict(revision=REV,proposal_sha256=FROZEN,evaluator_sources=receipts,references=refs)
if __name__=='__main__':
    print(json.dumps(acquire(),sort_keys=True,indent=2))
