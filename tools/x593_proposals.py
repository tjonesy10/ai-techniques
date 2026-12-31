import json,hashlib
from pathlib import Path
import sys
root=Path(sys.argv[1])
a=json.load(open('runs/X592-dev-001/manifest.json'));b=json.load(open('runs/X591-dev-001/manifest.json'))
rows=[]
def add(num,names,edges,latent,proxies,kind,notes,estimand=None):
 sid='scene_'+str(num).zfill(6)
 item=next(x for x in a['items'] if x['scene_id']==sid and x['graph_candidate'])
 cols=json.load(open(root/(sid+'-schema.json')))['columns']
 task=json.load(open(root/(sid+'-tasks.json')))
 labels={n:('latent' if n in latent else 'proxy_only' if n in proxies else 'direct') for n in names}
 obs={n:([n] if labels[n]=='direct' else sorted(c for c in cols if c.startswith(n) and c[len(n):].isdigit()) if labels[n]=='proxy_only' else []) for n in names}
 edge=[dict(source=names[i],target=names[j],line=l) for i,j,l in edges]
 result=None
 if kind=='edges_only':result={'edges':[{'from':e['source'],'to':e['target']} for e in edge]}
 if kind=='skeleton_edges':result={'skeleton_edges':[dict(zip(('a','b'),sorted((e['source'],e['target'])))) for e in edge]}
 receipts={r['path']:r['sha256'] for r in a['receipts']+b['receipts'] if '/'+sid+'/' in r['path']}
 rows.append(dict(scene_id=sid,task_id=item['task_id'],task_digest=item['task_digest'],source_digests=receipts,public_projection_sha256=hashlib.sha256((root/(sid+'-tasks.json')).read_bytes()).hexdigest(),variables=labels,observation_columns=obs,edges=edge,output_variant=kind,disposition='HOLD' if result is None else 'PROPOSE',response=result,estimand=estimand,notes=notes))
add(89,['Contact with Rabid Animal','Rabies Virus Infection','Hydrophobia Symptom'],[(0,1,3),(1,2,5)],[],['Contact with Rabid Animal'],'identifiable_boolean','Conceptual chain implies zero NDE if graph is complete and exclusion holds; observed exposure has only proxy columns. Do not conflate conceptual distribution with observed proxy distribution.',{'kind':'nde','x':'Contact with Rabid Animal','y':'Hydrophobia Symptom','mediators':['Rabies Virus Infection'],'x0':0,'x1':1,'conditional_conceptual_identifiable':True})
add(650,['Annual Precipitation Deficit','Watershed Groundwater Storage Capacity','Hydrological Drought Occurrence','Severe Municipal Water Shortage'],[(0,2,5),(1,2,5),(1,3,7),(2,3,7)],['Watershed Groundwater Storage Capacity'],['Annual Precipitation Deficit','Hydrological Drought Occurrence'],'edges_only','Hidden capacity retained; no direct precipitation-to-shortage edge asserted.')
add(681,['Pathogen Inoculum Size','Host Mucosal Immunity','Intestinal Pathophysiology Burden','Acute Diarrhea Occurrence'],[(0,2,5),(1,2,5),(1,3,7),(2,3,7)],['Host Mucosal Immunity'],[],'skeleton_edges','Return undirected adjacencies only, retaining hidden immunity.')
add(802,['Childhood Socioeconomic Status Index','Adult Height','Paternal Genetic Height Score','Paternal DNA Methylation Level at Growth-Associated Loci','Cumulative Alcohol Consumption','Thiamine Deficiency Status','Cognitive Impairment Severity Score'],[(0,1,3),(0,4,3),(2,1,5),(2,3,5),(3,1,5),(4,6,7),(4,5,7),(5,6,7)],[],['Paternal DNA Methylation Level at Growth-Associated Loci','Thiamine Deficiency Status'],'identifiable_boolean','Conceptually adjustment for alcohol blocks the backdoor if graph complete, consistency and positivity hold; treatment has only proxy columns and neither measurement identification nor support is established.',{'kind':'ett','x':'Thiamine Deficiency Status','y':'Cognitive Impairment Severity Score','mediators':[],'x0':0,'x1':1,'conditional_conceptual_identifiable':True,'adjustment':['Cumulative Alcohol Consumption']})
add(836,['Hydraulic Fracturing Operations','Well Integrity Failure','Groundwater Contamination'],[(0,1,3),(0,2,3),(1,2,3)],[],[],'edges_only','All three conceptual nodes directly named in schema.')
add(974,['Chronic Regional Poverty Level','Severe Drought Event','Famine Occurrence','Induced Abortion Practice'],[(0,2,3),(1,2,3),(0,3,5),(2,3,5)],['Chronic Regional Poverty Level'],[],'edges_only','Poverty unobserved; drought explicitly only indirect for fertility outcome.')
Path('runs/X593-dev-001/proposals.json').write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n')
