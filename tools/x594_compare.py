"""Compare fixed task outputs and conceptual judgments; operational HOLD isn't a prediction."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'runs/X593-dev-001/proposals.json'
R=ROOT/'runs/X594-dev-001/references.json'
def compare(proposals,refs):
    out=[]
    for p,r in zip(proposals,refs['references'],strict=True):
        assert (p['scene_id'],p['task_id'])==(r['scene_id'],r['task_id'])
        gold={tuple(e) for e in r['edges']}
        predicted={(e['source'],e['target']) for e in p['edges']}
        skeleton=lambda s:{tuple(sorted(e)) for e in s}
        row=dict(scene_id=p['scene_id'],task_id=p['task_id'],nodes_exact=set(p['variables'])==set(r['nodes']),
                 missing=sorted(gold-predicted),extra=sorted(predicted-gold),
                 directed_exact=gold==predicted,skeleton_exact=skeleton(gold)==skeleton(predicted),
                 operational_disposition=p['disposition'],task_exact=None,conditional_conceptual_exact=None)
        if p['response'] is not None:
            if p['output_variant']=='edges_only':
                candidate={(e['from'],e['to']) for e in p['response']['edges']}
            else:
                candidate={tuple(sorted((e['a'],e['b']))) for e in p['response']['skeleton_edges']}
                gold=skeleton(gold)
            row['task_exact']=candidate==gold
            row['task_f1']=2*len(candidate&gold)/(len(candidate)+len(gold)) if candidate or gold else 1.0
        else:
            assert p['estimand']['kind']==r['identification']['estimand_kind']
            row['conditional_conceptual_exact']=p['estimand']['conditional_conceptual_identifiable']==r['identification']['identifiable']
        out.append(row)
    return out
if __name__=='__main__':
    print(json.dumps(compare(json.loads(P.read_bytes()),json.loads(R.read_bytes())),sort_keys=True,indent=2))
