"""Freeze controlled synthetic questions over pinned actual evidence, then report outcomes."""
import argparse, collections, gzip, hashlib, itertools, json, pathlib, resource, time
from claim_expression import load_points,scope
from research_query import query

ROOT=pathlib.Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/X163-dev-001'
def dump(path,o):path.write_text(json.dumps(o,indent=2,sort_keys=True)+'\n')
def ranked(xs,salt,key):
    return sorted(xs,key=lambda x:hashlib.sha256((salt+key(x)).encode()).digest())
def make_plan(points):
    rows=list(points.values())
    alias=collections.defaultdict(list);scoped=collections.defaultdict(list)
    for p in rows:
        k=(p['experiment_id'],p['label'])
        alias[k].append(p['id']);scoped[k+(p['family'],)].append(p['id'])
    out=[]
    def emit(category,q,status,ids=(),op=None,axis=None,options=(),**extra):
        out.append(dict(id=f'Q{len(out)+1:03}',category=category,question=q,expected=dict(status=status,point_ids=list(ids),op=op,axis=axis,options=list(options)),**extra))
    for style in ('direct','scoped'):
        candidates=[p for p in rows if style=='direct' or len(scoped[(p['experiment_id'],p['label'],p['family'])])==1]
        def ref(p,n):
            if style=='direct':return p['id'].lower() if n%2 else p['id']
            return f'{p["experiment_id"]}/"{p["label"]}"' if n%2 else f'"{p["label"]}" ({p["experiment_id"]})'
        for op in ('value','delta','percent_cost_change','dominates'):
            pool=candidates if op=='value' else [(a,b) for a,b in itertools.permutations(candidates,2) if scope(a)==scope(b) and (op!='percent_cost_change' or b['cost_value']>0)]
            key=(lambda p:p['id']) if op=='value' else (lambda pair:'|'.join(p['id'] for p in pair))
            picks=ranked(pool,style+op,key)[:8]
            assert len(picks)==8
            for n,choice in enumerate(picks):
                a,b=(choice,None) if op=='value' else choice
                ar,br=ref(a,n),ref(b,n+1) if b else None
                axis=('quality' if n%2==0 else 'cost') if op in ('value','delta') else ('cost' if op=='percent_cost_change' else 'both')
                if op=='value':q=f'What is the {axis} value for {ar}?' if style=='direct' else f'Show {axis} of {ar}.'
                elif op=='delta':q=f'What is the signed {axis} delta: {ar} minus {br}?' if style=='direct' else f'Report the signed {axis} difference: {ar} minus {br}.'
                elif op=='percent_cost_change':q=f'What is the percent cost change of {ar} relative to {br}?' if style=='direct' else f'Report the percentage cost change of {ar} relative to {br}.'
                else:q=f'Does {ar} dominate {br} on the Pareto frontier?' if style=='direct' else f'Does {ar} dominate {br}?'
                if style=='scoped':
                    q=(f'In family "{a["family"]}", '+q) if n%2 else (q.rstrip('?.')+f' in family "{a["family"]}"?')
                emit(style,q,'READY',[a['id']]+([b['id']] if b else []),op,axis)
    duplicates=ranked([k for k,v in alias.items() if len(v)>1],'ambiguous',lambda k:'|'.join(k))[:32]
    assert len(duplicates)==32
    for exp,label in duplicates:
        emit('ambiguous',f'Report the cost value of {exp}/"{label}".','CLARIFY_REFERENCE',options=sorted(alias[(exp,label)]),alias=[exp,label])
    for n in range(16):
        r=f'FP-X163-missing-{n:02}' if n%2 else f'X999/"missing-{n:02}"'
        emit('unknown',f'What is the quality value for {r}?','UNKNOWN_REFERENCE')
    cross=ranked([(a,b) for a,b in itertools.permutations(rows,2) if scope(a)!=scope(b)],'cross',lambda pair:'|'.join(p['id'] for p in pair))[:16]
    for a,b in cross:emit('cross',f'Does {a["id"]} dominate {b["id"]}?','INCOMPARABLE',cross=[a['id'],b['id']])
    for n,p in enumerate(ranked(rows,'unsupported',lambda p:p['id'])[:16]):
        q=f'Summarize the design details of {p["id"]}.' if n%2 else f'What is the quality and cost value of {p["id"]}?'
        emit('unsupported',q,'CLARIFY_OPERATION')
    assert len(out)==144
    dump(RUN/'plan.json',out)
def run(points,output,timing):
    plan=json.loads((RUN/'plan.json').read_text())
    receipts=[]
    sec={}
    for policy in ('strict','greedy'):
        start=time.perf_counter()
        for row in plan:
            receipts.append(dict(id=row['id'],policy=policy,output=query(row['question'],points,greedy=policy=='greedy')))
        sec[policy]=time.perf_counter()-start
    output.write_bytes(gzip.compress((json.dumps(receipts,sort_keys=True)+'\n').encode(),mtime=0))
    dump(timing,dict(seconds=sec,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
def main():
    p=argparse.ArgumentParser();p.add_argument('--make-plan',action='store_true');p.add_argument('--repeat',action='store_true');a=p.parse_args()
    points=load_points(RUN/'source.jsonl')
    if a.make_plan:make_plan(points)
    else:run(points,RUN/('repeat.json.gz' if a.repeat else 'receipts.json.gz'),RUN/('repeat-timing.json' if a.repeat else 'timing.json'))
if __name__=='__main__':main()
