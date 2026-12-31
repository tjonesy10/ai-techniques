"""Frozen source hypotheses for X601. Source-only, no reference access."""
import copy,json,sys
from pathlib import Path
from tools.x601_dispatch import bind,proposal
from tools.x601_inputs import IDS

def hypotheses():
    return {
        'scene_000019':proposal(['Baseline Respiratory Disease Severity','Randomized Treatment Assignment','Acute Respiratory Failure','Patient Mortality'],
          [('observed',3)]*4,[(0,2,3),(1,2,3),(0,3,3),(1,3,3),(2,3,3)],(1,3)),
        'scene_000283':proposal(['Toxin Gene mRNA Expression Level','LdrD Toxic Protein Concentration','Toxin-Induced Membrane Permeabilization','Toxin-Induced Membrane Depolarization','Intracellular ATP Concentration','Extracellular Glucose Concentration','Dissolved Oxygen Tension'],
          [('observed',3)]*4+[('observed',5)]*3,[(0,1,3),(1,2,3),(1,3,3),(1,4,5),(3,4,5),(5,4,5),(6,4,5)],(0,2)),
        'scene_000391':proposal(['Duration of Occupational Chemical Exposure','Detection of Neurotoxic Metabolites Above Threshold','Neurological Seizure Occurrence'],
          [('observed',3),('observed',3),('observed',5)],[(0,1,3),(0,2,5),(1,2,5)]),
    }

def run(manifest,folder):
    if tuple(x['scene_id'] for x in manifest['items'])!=IDS or len(manifest['receipts'])!=25:raise ValueError('manifest scope')
    rows=[];rejected=0
    for row in manifest['items']:
        if not row['admitted']:continue
        sid=row['scene_id'];source=json.loads((folder/(sid+'.input.json')).read_bytes());p=hypotheses()[sid]
        r=bind(row,source,p)
        def reject(i,s,pp):
            try:bind(i,s,pp)
            except ValueError:return 1
            raise AssertionError('accepted mutation')
        rr=copy.deepcopy(row);rr['input_sha256']='0'*64
        rejected+=reject(rr,source,p)
        pp=copy.deepcopy(p);pp['operational']='RELEASE'
        rejected+=reject(row,source,pp)
        pp=copy.deepcopy(p);pp['nodes'][0]['conceptual']='measured'
        rejected+=reject(row,source,pp)
        pp=copy.deepcopy(p);pp['nodes'][0]['line']=2
        rejected+=reject(row,source,pp)
        pp=copy.deepcopy(p);pp['edges'][0]['target']='unknown'
        rejected+=reject(row,source,pp)
        pp=copy.deepcopy(p);pp['nodes'][0]['measured']='main'
        rejected+=reject(row,source,pp)
        if p['query']:
            pp=copy.deepcopy(p);pp['query'].reverse()
            rejected+=reject(row,source,pp)
        rows.append(r)
    if {r['scene_id'] for r in rows}!=set(hypotheses()):raise ValueError('hypothesis scope')
    return dict(rows=rows,mutations_rejected=rejected,reference_access=False)
if __name__=='__main__':
    manifest,folder,out=map(Path,sys.argv[1:])
    out.write_text(json.dumps(run(json.loads(manifest.read_bytes()),folder),sort_keys=True,indent=2)+'\n')
