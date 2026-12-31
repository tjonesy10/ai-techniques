"""Verify public CausalDS task identity; no source code execution or grading."""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path
from tools.x591_causalds import REV, MAIN, NoRedirect, strict_json

EXAM = 'data/benchmark/main/exam.json'
FIELDS = ('rung', 'task_type', 'output_variant', 'outcome_type', 'input_mode',
          'output_type', 'is_symbolic', 'prompt', 'response_schema', 'inputs', 'scoring_key')
GRAPH = {'identification', 'causal_sketch', 'counterfactual_identification'}

def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':')).encode()).hexdigest()

def selected(manifest):
    ids = {i for g in manifest['groups'] if g['cohort']=='qualification' for i in g['ids']}
    out = {}
    for r in manifest['receipts']:
        if r['path'].endswith('/schema.json'):
            path = r['path']
            sid = path.split('/')[4]
            if sid not in ids or sid in out: raise ValueError('source scope')
            out[sid] = path.split('/')[6]
    if len(ids)!=12 or set(out)!=ids: raise ValueError('qualification scope')
    return out

def wanted(tree, cohorts):
    if tree['sha']!=REV or tree['truncated']: raise ValueError('tree')
    paths = {EXAM} | {f'{MAIN}{s}/variants/{v}/tasks.json' for s,v in cohorts.items()}
    rows = {r['path']:r for r in tree['tree'] if r['type']=='blob' and r['path'] in paths}
    if set(rows)!=paths: raise ValueError('missing source')
    return rows

def verify(row, raw):
    h=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    if len(raw)!=row['size'] or h!=row['sha']:raise ValueError('immutable source mismatch')
    return {'path':row['path'],'size':len(raw),'git_blob':h,'sha256':hashlib.sha256(raw).hexdigest()}

def project(exam, maps, cohorts):
    results=[]; seen=set()
    for x in exam['items']:
        sid=x['scene_id']
        if sid not in cohorts: continue
        key=(sid,x['task_id'])
        if key in seen: raise ValueError('duplicate exam task')
        seen.add(key); public=maps[sid]
        if public['scene_id']!=sid: raise ValueError('scene substitution')
        variant=cohorts[sid]
        if x.get('observation_variant')!=variant or public.get('observation_variant')!=variant:
            raise ValueError('variant mismatch')
        matches=[t for t in public['tasks'] if t['task_id']==key[1]]
        if len(matches)!=1: raise ValueError('nonunique matching task')
        y=matches[0]
        mismatch=[k for k in FIELDS if k not in x or k not in y or x[k]!=y[k]]
        meta={k:x[k] for k in ('task_type','output_variant','rung','input_mode','output_type')}
        results.append(dict(scene_id=sid,task_id=key[1],variant=variant,**meta,
            exam_digest=digest({k:x.get(k) for k in FIELDS}),
            task_digest=digest({k:y.get(k) for k in FIELDS}),mismatch=mismatch,
            graph_candidate=not mismatch and x['task_type'] in GRAPH and x['input_mode']=='symbolic'))
    return sorted(results,key=lambda x:(x['scene_id'],x['task_id']))

def run(tree, prior, folder):
    cohorts=selected(prior); rows=wanted(tree,cohorts); receipts=[]; maps={}
    folder.mkdir(exist_ok=True,parents=True)
    for path,row in sorted(rows.items()):
        file=folder/(path.split('/')[4]+'.json' if path!=EXAM else 'exam.json')
        if file.exists(): raw=file.read_bytes()
        else:
            url='https://raw.githubusercontent.com/andleb/CausalDS/'+REV+'/'+path
            with urllib.request.build_opener(NoRedirect()).open(url,timeout=20) as response:
                if response.geturl()!=url:raise ValueError('redirect')
                raw=response.read(row['size']+1)
            verify(row,raw);file.write_bytes(raw)
        receipts.append(verify(row,raw))
        parsed=strict_json(raw)
        if path==EXAM:exam=parsed
        else:maps[path.split('/')[4]]=parsed
    return dict(revision=REV,cohorts=cohorts,receipts=receipts,
                whole_exam_transport_exposure=True,items=project(exam,maps,cohorts))

if __name__=='__main__':
    t,p,folder,out=map(Path,sys.argv[1:])
    out.write_text(json.dumps(run(strict_json(t.read_bytes()),strict_json(p.read_bytes()),folder),sort_keys=True,indent=2)+'\n')
