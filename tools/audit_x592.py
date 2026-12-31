"""Independent recount of selected source contracts; evaluator does not execute upstream."""
import copy, hashlib, json, sys
from pathlib import Path

FIELDS = set('rung task_type output_variant outcome_type input_mode output_type is_symbolic prompt response_schema inputs scoring_key'.split())
GRAPH = {'identification','causal_sketch','counterfactual_identification'}

def check(tree, prior, result, folder):
    ids = set().union(*(set(g['ids']) for g in prior['groups'] if g['cohort']=='qualification'))
    variants = {x['path'].split('/')[4]:x['path'].split('/')[6]
                for x in prior['receipts'] if x['path'].endswith('schema.json')}
    assert len(ids)==12 and ids==set(variants) and variants==result['cohorts']
    assert result['revision']==tree['sha']==prior['revision'] and not tree['truncated']
    assert result['whole_exam_transport_exposure'] is True
    prefix='data/benchmark/main/'
    paths={prefix+'exam.json':folder/'exam.json'}
    paths.update({prefix+f'scenes/{s}/variants/{variants[s]}/tasks.json':folder/(s+'.json') for s in ids})
    lookup={r['path']:r for r in tree['tree'] if r['type']=='blob'}
    assert len(result['receipts'])==len(paths)==13
    assert {r['path'] for r in result['receipts']}==set(paths)
    for r in result['receipts']:
        p=r['path']; b=paths[p].read_bytes(); oid=hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()
        assert r=={'path':p,'size':len(b),'git_blob':oid,'sha256':hashlib.sha256(b).hexdigest()}
        assert lookup[p]['sha']==oid and lookup[p]['size']==len(b)
    # Use an indexed join instead of the acquisition path's nested search.
    index={}
    for sid in ids:
        public=json.loads((folder/(sid+'.json')).read_bytes())
        assert public['scene_id']==sid and public['observation_variant']==variants[sid]
        for y in public['tasks']:
            key=sid,y['task_id']
            assert key not in index
            index[key]=y
    def h(x):
        return hashlib.sha256(json.dumps({k:x[k] for k in FIELDS},sort_keys=True,
                            separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    expected={}
    for x in json.loads((folder/'exam.json').read_bytes())['items']:
        sid=x['scene_id']
        if sid not in ids:continue
        key=sid,x['task_id']
        assert key not in expected and x['observation_variant']==variants[sid]
        y=index[key]
        delta=sorted(k for k in FIELDS if x[k]!=y[k])
        expected[key]=(h(x),h(y),delta,x['task_type'] in GRAPH and x['input_mode']=='symbolic' and not delta,
                        tuple(x[k] for k in ('task_type','output_variant','rung','input_mode','output_type')),variants[sid])
    assert len(result['items'])==len(expected)
    assert {tuple((r['scene_id'],r['task_id'])) for r in result['items']}==set(expected)
    for r in result['items']:
        key=r['scene_id'],r['task_id']
        got=r['exam_digest'],r['task_digest'],sorted(r['mismatch']),r['graph_candidate'],tuple(r[k] for k in ('task_type','output_variant','rung','input_mode','output_type')),r['variant']
        assert got==expected[key]
    return {'items':len(expected),'scenes_with_items':len({k[0] for k in expected}),
            'exact':sum(not t[2] for t in expected.values()),'graph_candidates':sum(t[3] for t in expected.values()),
            'public_receipts':len(paths),'public_bytes':sum(p.stat().st_size for p in paths.values())}

def mutations(tree, prior, result, folder):
    cases=[]
    for name, fn in [
      ('forbidden path',lambda o:o['receipts'][0].update(path='data/benchmark/main/scenes_private/scene_000089/ground_truth.json')),
      ('bad digest',lambda o:o['receipts'][0].update(sha256='0'*64)),
      ('missing item',lambda o:o['items'].pop()),
      ('wrong variant',lambda o:o['items'][0].update(variant='invalid')),
      ('wrong task digest',lambda o:o['items'][0].update(task_digest='0'*64)),
      ('false graph flag',lambda o:o['items'][0].update(graph_candidate=not o['items'][0]['graph_candidate'])),
      ('hide whole-file exposure',lambda o:o.update(whole_exam_transport_exposure=False))]:
        m=copy.deepcopy(result);fn(m)
        try:check(tree,prior,m,folder)
        except (AssertionError,KeyError,ValueError):cases.append(name)
        else:raise AssertionError('accepted mutant: '+name)
    return cases

if __name__=='__main__':
    t,p,r,f,o=map(Path,sys.argv[1:])
    tree,prior,result=[json.loads(x.read_bytes()) for x in (t,p,r)]
    audit=check(tree,prior,result,f)
    rejected=mutations(tree,prior,result,f)
    o.write_text(json.dumps(dict(audit=audit,rejected_mutations=rejected),sort_keys=True,indent=2)+'\n')
    print(audit, 'rejected',len(rejected))
