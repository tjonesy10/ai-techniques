"""Mechanical graph contract checker; not semantic truth or causal identification."""
import copy
import hashlib
import json
import sys
from pathlib import Path

def load(path):
    return json.loads(Path(path).read_text())

def require(condition, message):
    if not condition:
        raise ValueError(message)

def verify(rows, folder, previous, contracts):
    expected = {x['scene_id']: x for x in contracts['items'] if x['graph_candidate']}
    require(len(rows) == len(expected) == 6 and {x['scene_id'] for x in rows} == set(expected), 'scope')
    for row in rows:
        sid = row['scene_id']
        item = expected[sid]
        require((row['task_id'], row['task_digest'], row['output_variant']) ==
                (item['task_id'], item['task_digest'], item['output_variant']), 'contract')
        sources = {r['path']:r['sha256'] for r in previous['receipts']+contracts['receipts'] if '/'+sid+'/' in r['path']}
        require(len(sources)==3 and row['source_digests']==sources,'receipts')
        for name in ('story.md','schema.json'):
            raw = (folder / (sid+'-'+name)).read_bytes()
            require(hashlib.sha256(raw).hexdigest()==next(v for p,v in sources.items() if p.endswith('/'+name)), 'source bytes')
        projection = (folder/(sid+'-tasks.json')).read_bytes()
        require(hashlib.sha256(projection).hexdigest()==row['public_projection_sha256'], 'projection bytes')
        task = json.loads(projection)
        story = (folder/(sid+'-story.md')).read_text()
        cols = load(folder/(sid+'-schema.json'))['columns']
        nodes = row['variables']
        require(nodes and all(n in story for n in nodes), 'named nodes')
        observed=row['observation_columns']
        require(set(observed)==set(nodes),'observation coverage')
        seen=[]
        for n,kind in nodes.items():
            candidates=observed[n]
            require(kind in {'direct','latent','proxy_only'},'kind')
            require(all(c in cols for c in candidates),'column')
            if kind=='direct':require(candidates==[n],'direct')
            if kind=='latent':require(not candidates and n not in cols,'latent')
            if kind=='proxy_only':
                require(n not in cols and candidates and all(c.startswith(n) and c[len(n):].isdigit() for c in candidates),'proxy')
            seen.extend(candidates)
        require(len(seen)==len(set(seen)) and set(seen)==set(cols),'column partition')
        edges=[]
        for e in row['edges']:
            s,t,l=e['source'],e['target'],e['line']
            require(s in nodes and t in nodes and s!=t and (s,t) not in edges,'edge')
            require(type(l) is int and 1<=l<=len(story.splitlines()) and story.splitlines()[l-1].strip(),'line')
            edges.append((s,t))
        remaining=set(nodes)
        while remaining:
            roots={n for n in remaining if not any(t==n and s in remaining for s,t in edges)}
            require(roots,'cycle')
            remaining-=roots
        if item['output_variant']=='identifiable_boolean':
            q=row['estimand']
            require(row['disposition']=='HOLD' and row['response'] is None,'unqualified identification')
            require(q['kind']==task['inputs']['estimand_kind'] and q['x0']==task['inputs']['x0'] and q['x1']==task['inputs']['x1'],'estimand')
            require(q['x'] in nodes and q['y'] in nodes and all(m in nodes for m in q['mediators']),'estimand nodes')
            require(q['mediators']==task['inputs'].get('mediators',[]),'mediator')
        else:
            require(row['disposition']=='PROPOSE' and row['estimand'] is None,'sketch disposition')
            if item['output_variant']=='edges_only':
                require(row['response']=={'edges':[{'from':s,'to':t} for s,t in edges]},'directed output')
            else:
                require(row['response']=={'skeleton_edges':[dict(zip(('a','b'),sorted((s,t)))) for s,t in edges]},'skeleton output')
    return {'proposals':len(rows),'sketch_proposals':sum(r['disposition']=='PROPOSE' for r in rows),'identification_holds':sum(r['disposition']=='HOLD' for r in rows),'nodes':sum(len(r['variables']) for r in rows),'edges':sum(len(r['edges']) for r in rows),'direct':sum(list(r['variables'].values()).count('direct') for r in rows),'latent':sum(list(r['variables'].values()).count('latent') for r in rows),'proxy_only':sum(list(r['variables'].values()).count('proxy_only') for r in rows),'receipts':sum(len(r['source_digests']) for r in rows)}

def check_mutations(rows, folder, prior, contracts):
    changes=[
        lambda r:r.pop(),
        lambda r:r[0].update(task_digest='0'*64),
        lambda r:r[0]['source_digests'].clear(),
        lambda r:r[0]['edges'][0].update(line=999),
        lambda r:r[0]['edges'][0].update(target='unknown'),
        lambda r:r[0]['edges'].append({'source':'Hydrophobia Symptom','target':'Contact with Rabid Animal','line':5}),
        lambda r:r[0].update(response={'identifiable':True},disposition='PROPOSE'),
        lambda r:r[1]['observation_columns'].clear(),
        lambda r:r[2].update(response={'edges':[]}),
    ]
    rejected=0
    for mutate in changes:
        copy_rows=copy.deepcopy(rows); mutate(copy_rows)
        try:verify(copy_rows,folder,prior,contracts)
        except ValueError:rejected+=1
    return rejected

if __name__=='__main__':
    folder=Path(sys.argv[1])
    rows=load('runs/X593-dev-001/proposals.json')
    prior=load('runs/X591-dev-001/manifest.json')
    contracts=load('runs/X592-dev-001/manifest.json')
    result=verify(rows,folder,prior,contracts)
    result['rejected_mutations']=check_mutations(rows,folder,prior,contracts)
    require(result['rejected_mutations']==9,'mutants')
    print(json.dumps(result,sort_keys=True,indent=2))
