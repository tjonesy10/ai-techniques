"""Source-only hand-authored hypotheses; evidence binding is not causal truth."""
import copy
import json
import sys
from pathlib import Path
from tools.x599_inputs import encode,sha
from tools.x598_backdoor import solve
from tools.x598_oracle import verify

# Exact names abbreviated only inside this transcription.
def proposal(names, statuses, edges, kind, roles=None):
    return dict(nodes=[dict(name=n,status=s,line=l) for n,(s,l) in zip(names,statuses,strict=True)],
                edges=[dict(source=names[a],target=names[b],line=l) for a,b,l in edges],
                kind=kind,query=[] if roles is None else [names[i] for i in roles],
                operational="HOLD")
def hypotheses():
    return {
        "scene_000353":proposal(
            ["Residential Radon Exposure Level","DNA Repair Pathway Genetic Risk Score","Primary Lung Carcinoma","Malignancy-Induced Respiratory Failure"],
            [("observed",3),("latent",3),("observed",5),("observed",7)],
            [(0,2,5),(1,2,5),(2,3,7),(1,3,7)],"adjustment_count",(2,3)),
        "scene_000098":proposal(
            ["Rotor Diameter","Low Frequency Noise Emission","Noise Complaint Filed"],
            [("observed",3),("observed",3),("observed",5)],[(0,1,3),(0,2,5),(1,2,5)],"ett",(1,2)),
        "scene_000744":proposal(
            ["Latent Terrorism Threat Level","Randomized Security Alert Threshold Calibration Parameter","Airport Security Alert Index","Average Flight Delay Duration"],
            [("latent",3),("calibration_only",3),("observed",3),("observed",3)],
            [(0,2,3),(1,2,3),(0,3,3),(2,3,3)],"skeleton"),
        "scene_000021":proposal(
            ["Storm Severity","Number of Road Closures","Power Outage Occurred"],
            [("observed",3),("observed",5),("conceptual_only",5)],[(0,1,5),(0,2,5)],"method",(2,1)),
    }
def nodes_line(p,name):
    return next(n['line'] for n in p['nodes'] if n['name']==name)

def bind(row,source,p):
    if not row['admitted'] or sha(encode(source))!=row['input_sha256']:
        raise ValueError("input identity")
    if set(p)!={"nodes","edges","kind","query","operational"} or p['operational']!='HOLD':
        raise ValueError("proposal shape/authority")
    lines=source['story'].splitlines()
    def at(l):
        if type(l) is not int or not 1<=l<=len(lines):raise ValueError("line")
        return lines[l-1]
    schema=source['schema']
    main=set(schema['datasets']['data.parquet']['columns'])
    calibration=set(schema['datasets'].get('calibration.parquet',{}).get('columns',{}))
    nodes={}
    for n in p['nodes']:
        if set(n)!={'name','status','line'} or n['name'] in nodes or n['name'] not in at(n['line']):
            raise ValueError("node reference")
        name,status=n['name'],n['status']
        if status=='observed' and name not in main:raise ValueError("not exact observed column")
        if status=='latent' and (name in main or name in calibration):raise ValueError("latent conflict")
        if status=='calibration_only' and (name not in calibration or name in main):raise ValueError("calibration conflict")
        if status=='conceptual_only' and (name in main or name not in source['inputs'].get('observed_vars',[])):
            raise ValueError("conceptual authority")
        if status not in {'observed','latent','calibration_only','conceptual_only','uncertain'}:raise ValueError("status")
        nodes[name]=status
    edges=[]
    for e in p['edges']:
        if set(e)!={'source','target','line'}:raise ValueError("edge schema")
        a,b=e['source'],e['target']
        if a not in nodes or b not in nodes or a==b or [a,b] in edges or (a not in at(e['line']) and a not in at(nodes_line(p,a))) or b not in at(e['line']):
            # Some edges describe a named antecedent in the immediately preceding paragraph.
            raise ValueError("edge evidence address")
        edges.append([a,b])
    # Independent acyclicity check even when not executable.
    pending=set(nodes)
    while pending:
        ready=pending-{b for a,b in edges if a in pending}
        if not ready:raise ValueError("cycle")
        pending-=ready
    kind=p['kind'];q=p['query'];inputs=source['inputs']
    if kind=='skeleton':
        if row['task_type']!='causal_sketch' or q:raise ValueError("skeleton scope")
    else:
        if len(q)!=2 or len(set(q))!=2 or not set(q)<=set(nodes) or any(n not in source['prompt'] for n in q):
            raise ValueError("query binding")
        if f"**{q[0]}** on **{q[1]}**" not in source['prompt']:
            raise ValueError("query roles")
        if kind=='ett' and (row['task_type']!='counterfactual_identification' or inputs.get('estimand_kind')!='ett'):raise ValueError("ETT scope")
        if kind in ('adjustment_count','method') and row['task_type']!='identification':raise ValueError("ATE scope")
        if kind not in ('ett','adjustment_count','method'):raise ValueError("query kind")
    out=dict(scene_id=row['scene_id'],source_sha256=row['input_sha256'],contract_sha256=row['contract_sha256'],
             proposal_sha256=sha(encode(p)),proposal=p,operational='HOLD',
             extra_columns=sorted(main-set(nodes)),graph_receipt=None,disposition='HOLD_UNSUPPORTED_ESTIMAND')
    if kind=='skeleton':
        out['disposition']='SKELETON_HYPOTHESIS'
    elif kind in ('adjustment_count','method'):
        obs={n for n,s in nodes.items() if s in ('observed','conceptual_only')}
        permitted=set(inputs.get('available_vars',inputs.get('observed_vars',[])))|set(q)
        if obs==permitted and not any(s in ('uncertain','calibration_only') for s in nodes.values()):
            case=dict(nodes=list(nodes),edges=edges,observed=sorted(obs),treatment=q[0],outcome=q[1])
            r=solve(case)
            if not verify(case,r):raise ValueError('solver mismatch')
            out.update(graph_receipt=r,disposition='CONCEPTUAL_BACKDOOR_CHECK_ONLY')
    return out

def run(manifest,folder):
    results=[];rejected=0
    for row in manifest['items']:
        if not row['admitted']:continue
        sid=row['scene_id'];source=json.loads((folder/(sid+'.input.json')).read_bytes())
        p=hypotheses()[sid]
        r=bind(row,source,p)
        # These tamper checks test scope/identity, not whether an in-scope edge is correct.
        def reject(rr,ss,pp):
            try:bind(rr,ss,pp)
            except ValueError:return 1
            raise AssertionError("accepted mutation")
        rr=copy.deepcopy(row);rr['input_sha256']='0'*64
        rejected+=reject(rr,source,p)
        pp=copy.deepcopy(p);pp['operational']='RELEASE'
        rejected+=reject(row,source,pp)
        pp=copy.deepcopy(p);pp['edges'][0]['target']='unknown'
        rejected+=reject(row,source,pp)
        pp=copy.deepcopy(p);pp['nodes'][0]['line']=2
        rejected+=reject(row,source,pp)
        pp=copy.deepcopy(p);pp['nodes'][0]['status']='invented'
        rejected+=reject(row,source,pp)
        pp=copy.deepcopy(p);pp['kind']='other_id'
        rejected+=reject(row,source,pp)
        if p['query']:
            pp=copy.deepcopy(p);pp['query'].reverse()
            rejected+=reject(row,source,pp)
        if sid in {'scene_000744','scene_000021'}:
            pp=copy.deepcopy(p)
            next(n for n in pp['nodes'] if n['status'] in ('calibration_only','conceptual_only'))['status']='observed'
            rejected+=reject(row,source,pp)
        results.append(r)
    if set(hypotheses())!={r['scene_id'] for r in results}:raise ValueError('proposal coverage')
    return dict(results=results,rejected_mutations=rejected,reference_access=False)
if __name__=='__main__':
    manifest,folder,out=map(Path,sys.argv[1:])
    out.write_text(json.dumps(run(json.loads(manifest.read_bytes()),folder),sort_keys=True,indent=2)+'\n')
