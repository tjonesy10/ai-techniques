"""Agent-authored source interpretations, not an automatic language parser or gold."""
import sys
from pathlib import Path
from tools.x596_dory_proposals import digest,strict_json,write
# Node order follows the public source's mechanisms; edge tuples include story lines.
GRAPHS={
'000867':(
['Baseline Hyperandrogenism Severity Score','Monthly Co-payment for Spironolactone','Spironolactone Treatment','Menstrual Irregularity Occurrence'],
[(0,2,3),(1,2,3),(0,3,3),(2,3,3)],(2,3),
{'adjustment_sets':'non_id'},'HOLD','Latent common cause; instrument alone does not identify unrestricted population ATE.'),
'000114':(
['Neighborhood Violent Crime Rate','Underlying Community Distrust in Police','Officer-Involved Shooting Incidents','Calls for an Independent Civilian Police Review Board'],
[(0,2,5),(1,2,5),(1,3,7),(2,3,7)],(2,3),
{'n':'non_id'},'HOLD','Unmeasured common cause; no stated identifying assumption beyond the graph.'),
'000998':(
['Adult Onchocerca Worm Burden','Multiple Palpable Nodules Present','Dermal Microfilarial Density','Pruritus Intensity','Clinically Significant Nodule Discomfort'],
[(0,1,3),(0,2,3),(2,3,5),(0,4,7),(1,4,7)],(1,4),
{'adjustment_sets':[['Adult Onchocerca Worm Burden']]},'HOLD','Single direct backdoor; proxy-variant measurement equivalence not established.'),
'000977':(
['Pre-war Agricultural Labor Force','Years since 1941','Unanticipated Lend-Lease Food Export Quota','Unanticipated Weather-Induced Crop Shortfall','Wartime Agricultural Production Demand','Severe Agricultural Labor Shortage'],
[(0,4,5),(1,4,5),(2,4,5),(3,4,5),(0,5,7),(1,5,7),(4,5,7)],(1,5),
{'adjustment_sets':[[]]},'CONCEPTUAL_ONLY','Exogenous treatment; empty adjustment set; no actual numerical identification claimed.'),
'000750':(
['Lightning Strike Frequency Anomaly','Residual Property Value orthogonal to regional climate','Wildfire Severity','Insurance Claim Amount'],
[(0,2,3),(1,2,3),(1,3,5),(2,3,5)],None,
None,'CONCEPTUAL_ONLY','Undirected sketch includes latent variable.')
}
def make(raw,out):
    inputs=strict_json((out/'inputs.json').read_bytes())
    rows=[]
    for item in inputs['items']:
        sid=item['scene_id'];p=raw/(sid+'.input.json')
        if digest(p)!=item['input_sha256']:raise ValueError('source')
        src=strict_json(p.read_bytes()); lines=src['story'].splitlines()
        nodes,edges,target,response,operation,reason=GRAPHS[sid[-6:]]
        if any(not 0<=a<b<len(nodes) or not 1<=l<=len(lines) or not lines[l-1] for a,b,l in edges):raise ValueError('edge')
        if any(n.casefold() not in src['story'].casefold() for n in nodes):raise ValueError('node source')
        if target and any(nodes[i] not in src['prompt'] for i in target):raise ValueError('intent')
        if response is None:response={'skeleton_edges':[{'a':nodes[a],'b':nodes[b]} for a,b,l in edges]}
        rows.append(dict(scene_id=sid,input_sha256=item['input_sha256'],nodes=nodes,edges=[dict(source=nodes[a],target=nodes[b],story_line=l) for a,b,l in edges],query=[nodes[i] for i in target] if target else None,proposal=response,operational=operation,reason=reason))
    write(out/'typed.json',dict(provenance='Research-agent authored from public text; not a zero-human-cost baseline',rows=rows))
if __name__=='__main__':make(*map(Path,sys.argv[1:]))
