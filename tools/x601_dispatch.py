"""Bounded conceptual task dispatcher; not an operational causal estimator."""
from tools.x599_inputs import encode,sha
from tools.x598_backdoor import solve,closure
from tools.x598_oracle import verify

def proposal(names,statuses,edges,roles=()):
    return dict(nodes=[dict(name=n,conceptual=s,line=l) for n,(s,l) in zip(names,statuses,strict=True)],
                edges=[dict(source=names[a],target=names[b],line=l) for a,b,l in edges],
                query=[names[i] for i in roles],operational='HOLD')

def bind(row,source,p):
    if not row['admitted'] or sha(encode(source))!=row['input_sha256']:raise ValueError('source identity')
    if set(p)!={'nodes','edges','query','operational'} or p['operational']!='HOLD':raise ValueError('proposal authority')
    lines=source['story'].splitlines()
    def at(l):
        if type(l) is not int or not 1<=l<=len(lines):raise ValueError('line')
        return lines[l-1]
    main=set(source['schema']['datasets']['data.parquet']['columns'])
    calib=set(source['schema']['datasets'].get('calibration.parquet',{}).get('columns',{}))
    nodes={};axes=[]
    inputs=source['inputs'];q=p['query']
    if type(q) is not list or len(set(q))!=len(q):raise ValueError('query')
    declared=None
    if 'observed_vars' in inputs:declared=set(inputs['observed_vars'])
    elif 'available_vars' in inputs:declared=set(inputs['available_vars'])|set(q)
    for n in p['nodes']:
        if set(n)!={'name','line','conceptual'} or n['name'] in nodes or n['name'] not in at(n['line']):raise ValueError('node address')
        name=n['name'];status=n['conceptual']
        if status not in ('observed','latent','unknown'):raise ValueError('conceptual status')
        measured='main' if name in main else 'calibration_only' if name in calib else 'absent'
        if declared is not None and ((name in declared)!=(status=='observed')):raise ValueError('explicit mask conflict')
        nodes[name]=n
        axes.append(dict(name=name,conceptual=status,measured=measured,conceptual_basis='task_mask' if declared is not None and name in declared else 'source_hypothesis'))
    if not nodes or (declared is not None and not declared<=set(nodes)):raise ValueError('incomplete scope')
    edges=[]
    for e in p['edges']:
        if set(e)!={'source','target','line'}:raise ValueError('edge shape')
        a,b=e['source'],e['target']
        if a==b or [a,b] in edges or a not in nodes or b not in nodes or (a not in at(e['line']) and a not in at(nodes[a]['line'])) or b not in at(e['line']):raise ValueError('edge source')
        edges.append([a,b])
    pending=set(nodes)
    while pending:
        ready=pending-{b for a,b in edges if a in pending}
        if not ready:raise ValueError('cycle')
        pending-=ready
    kind=row['task_id'].split('__')
    if row['task_type']=='causal_sketch':
        if q:raise ValueError('sketch roles')
    elif len(q)!=2 or not set(q)<=set(nodes) or f'**{q[0]}** on **{q[1]}**' not in source['prompt']:raise ValueError('query roles')
    out=dict(scene_id=row['scene_id'],source_sha256=row['input_sha256'],contract_sha256=row['contract_sha256'],proposal_sha256=sha(encode(p)),proposal=p,axes=axes,extra_main=sorted(main-set(nodes)),graph_receipt=None,answer=None,reason='UNSUPPORTED',operational='HOLD')
    def answer(obj):
        if set(source['response_schema'].get('properties',{}))!=set(obj):return
        out.update(answer=obj,reason='CONCEPTUAL_CANDIDATE')
    if kind==['causal_sketch','edges_only']:
        answer({'edges':[{'from':a,'to':b} for a,b in edges]})
    elif kind==['causal_sketch','skeleton_edges']:
        answer({'skeleton_edges':[{'a':a,'b':b} for a,b in sorted({tuple(sorted(e)) for e in edges})]})
    elif row['task_type']=='identification' and declared is not None and all(n['conceptual']!='unknown' for n in nodes.values()) and set(q)<=declared:
        case=dict(nodes=list(nodes),edges=edges,observed=sorted(declared),treatment=q[0],outcome=q[1])
        r=solve(case)
        if not verify(case,r):raise ValueError('independent oracle disagreement')
        out['graph_receipt']=r
        no_path=q[1] not in closure({q[0]},edges)
        # Separate reachability check using explicit path search.
        def reaches(cur):
            return cur==q[1] or any(reaches(b) for a,b in edges if a==cur)
        if no_path==reaches(q[0]):raise ValueError('reachability disagreement')
        if kind==['identification','method_label']:
            if no_path:answer({'method':'trivial_zero'})
            elif r['count']:answer({'method':'backdoor'})
        elif kind==['identification','n_valid_adjustment_sets'] and r['count']:
            answer({'n':r['count']})
        elif kind==['identification','all_minimal_adjustment_sets'] and r['count']:
            answer({'adjustment_sets':r['minimum_cardinality']})
        if out['answer'] is None and not r['count']:out['reason']='NO_BACKDOOR_NOT_NON_ID'
    return out
