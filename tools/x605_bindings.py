"""Source-only graph hypotheses on the four X604 projections."""
import copy,json,sys
from pathlib import Path
from tools.x601_dispatch import bind,proposal
from tools.x599_inputs import sha,encode

MANIFEST='d7f5bd829df38bd95cd2d6a9ddc665346b178db83e3db9162f4727b9a5e3015a'
IDS=('scene_000372','scene_000741','scene_000202','scene_000511')

def hypotheses():
    return {
        IDS[0]:proposal(['Airway Bacterial Load','Systemic Sepsis','Radiographic Infiltrate Volume'],
                        [('observed',3),('observed',5),('observed',3)],[(0,1,5),(0,2,3),(1,2,5)],(1,2)),
        IDS[1]:proposal(['Intrinsic Water Activity','Antifungal Preservative Concentration','Mold Presence','Spoilage Severity Index'],
                        [('latent',3),('observed',5),('observed',5),('observed',7)],[(0,2,5),(0,3,7),(1,2,5),(2,3,7)],(2,3)),
        IDS[2]:proposal(['South African Ancestry Proportion','KWE Risk Allele Presence','Weekly Cold Exposure Duration','Erythema Severity Score'],
                        [('observed',3),('observed',3),('observed',3),('observed',5)],[(0,1,3),(0,2,3),(1,3,5),(2,3,5)],(1,3)),
        IDS[3]:proposal(['Level of Filipino Nationalist Consciousness',"Sales of Rizal's Novels Noli Me Tangere",'Enrollment in Secular Private Academies','Propaganda Movement Anti-Friar Pamphlet Distribution','La Liga Filipina Membership','Katipunan Chapter Established in Province','Monthly Frequency of Armed Revolutionary Skirmishes'],
                        [('observed',3)]*6+[('observed',5)],[(0,i,3) for i in range(1,6)]+[(0,6,5),(5,6,5)],(5,6)),
    }

def reject(row,source,p):
    try:bind(row,source,p)
    except ValueError:return 1
    raise AssertionError('accepted corrupted proposal')

def run(manifest_bytes,folder):
    if sha(manifest_bytes)!=MANIFEST:raise ValueError('manifest identity')
    manifest=json.loads(manifest_bytes)
    if tuple(x['scene_id'] for x in manifest['items'])!=IDS or len(manifest['receipts'])!=13:raise ValueError('scope')
    rows=[];controls=0
    for row in manifest['items']:
        sid=row['scene_id'];source=json.loads((folder/(sid+'.input.json')).read_bytes());p=hypotheses()[sid]
        r=bind(row,source,p)
        rr=copy.deepcopy(row);rr['input_sha256']='0'*64
        controls+=reject(rr,source,p)
        for key,value in [('operational','RELEASE'),('query',list(reversed(p['query'])))]:
            pp=copy.deepcopy(p);pp[key]=value;controls+=reject(row,source,pp)
        for key,value in [('conceptual','measured'),('line',2),('measured','main')]:
            pp=copy.deepcopy(p);pp['nodes'][0][key]=value;controls+=reject(row,source,pp)
        pp=copy.deepcopy(p);pp['edges'][0]['target']='unknown';controls+=reject(row,source,pp)
        rows.append(r)
    return dict(rows=rows,mutations_rejected=controls,reference_access=False,all_hold=all(r['operational']=='HOLD' for r in rows),manifest_sha256=MANIFEST)

if __name__=='__main__':
    m,folder,out=map(Path,sys.argv[1:])
    out.write_text(json.dumps(run(m.read_bytes(),folder),sort_keys=True,indent=2)+'\n')
