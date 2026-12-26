"""X164 replay over actual pinned source and explicit simulated changes."""
import argparse,collections,copy,hashlib,json,pathlib,resource,tempfile,time,lzma
from claim_expression import load_points
from research_query import query
from text_query_board import QueryBoard,ReferenceIndex
ROOT=pathlib.Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/X164-dev-001'
def load(p):return json.loads(p.read_text())
def dump(p,obj):p.write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')
def ranked(xs,salt,key=str):
    return sorted(xs,key=lambda x:hashlib.sha256((salt+key(x)).encode()).digest())
def make_plan(points,questions):
    ready=[q for q in questions if q['expected']['status']=='READY']
    ids={i for q in ready for i in q['expected']['point_ids']}
    events=[[],[],[],[],[dict(action='restore')],[]]
    for i in ranked(ids,'cost')[:12]:events[1].append(dict(action='cost',id=i))
    alias_ids={i for q in ready if q['category']=='scoped' for i in q['expected']['point_ids']}
    alias_ids=ranked(alias_ids,'duplicate')
    for n,i in enumerate(alias_ids[:8]):
        row=copy.deepcopy(points[i]);row.update(id=f'FP-X164-sim-duplicate-{n}',run_id=f'RUN-X164-sim-duplicate-{n}')
        events[2].append(dict(action='add',row=row))
    unknown=[q for q in questions if q['category']=='unknown'][:8]
    exemplar=points[ranked(points,'example')[0]]
    for n,q in enumerate(unknown):
        row=copy.deepcopy(exemplar);row.update(id=f'FP-X164-sim-arrival-{n}',run_id=f'RUN-X164-sim-arrival-{n}')
        # Unknown cohort uses structured literal names.
        if n%2:row['id']=f'FP-X163-missing-{n:02}'
        else:row.update(experiment_id='X999',label=f'missing-{n:02}')
        events[2].append(dict(action='add',row=row))
    amb=[q for q in questions if q['category']=='ambiguous']
    for q in ranked(amb,'withdraw',lambda q:q['id'])[:8]:
        for i in q['expected']['options'][1:]:events[3].append(dict(action='withdraw',id=i))
    pairs=[q for q in ready if q['expected']['op']=='dominates']
    for i in ranked({q['expected']['point_ids'][1] for q in pairs},'scope')[:8]:events[3].append(dict(action='boundary',id=i))
    row=copy.deepcopy(exemplar);row.update(id='FP-X164-irrelevant',experiment_id='X164',label='unrelated simulated row',run_id='RUN-X164-irrelevant')
    events[5].append(dict(action='add',row=row))
    dump(RUN/'mutations.json',events)
def update(base,points,events):
    for e in events:
        action=e['action']
        if action=='restore':points=copy.deepcopy(base)
        elif action=='add':points[e['row']['id']]=copy.deepcopy(e['row'])
        elif action=='withdraw':points.pop(e['id'],None)
        elif e['id'] in points:
            p=points[e['id']]
            if action=='cost':p['cost_value']=p['cost_value']*1.25+0.001
            elif action=='boundary':p['boundary']+=' | simulated revised scope'
    return points
def run(base,questions,events):
    rows=[];timings=collections.Counter();totals={k:collections.Counter() for k in ('exact','point','dependency')};storage={};prior={}
    points=copy.deepcopy(base)
    with tempfile.TemporaryDirectory(prefix='x164-') as tmp:
        for wave,es in enumerate(events):
            points=update(base,points,es)
            start=time.perf_counter();idx=ReferenceIndex(points);timings['index']+=time.perf_counter()-start
            for policy in ('exact','point','dependency'):
                start=time.perf_counter()
                board=QueryBoard(pathlib.Path(tmp)/(policy+'.sqlite')) if policy!='exact' else None
                for q in questions:
                    s=q['question'];cur=idx.dependency(s)
                    r=board.get(s,idx,wave,policy) if board else dict(hit=False,dependency=cur,current=cur,created=wave,output=query(s,points))
                    r.update(wave=wave,id=q['id'],policy=policy)
                    rows.append(r);totals[policy].update(evaluations=int(not r['hit']),hits=int(r['hit']))
                if board:
                    board.close();storage[policy]=(pathlib.Path(tmp)/(policy+'.sqlite')).stat().st_size
                timings[policy]+=time.perf_counter()-start
            current={r['id']:r for r in rows[-len(questions):]}
            assert all(r['policy']=='dependency' for r in current.values())
            if wave:
                start=time.perf_counter()
                for q in questions:
                    r=prior[q['id']];cur=idx.dependency(q['question']);ok=cur==r['dependency']
                    rows.append(dict(wave=wave,id=q['id'],policy='late',release=ok,dependency=r['dependency'],current=cur,created=r['created'],output=r['output'] if ok else None))
                timings['late']+=time.perf_counter()-start
            prior=current
    return rows,dict(seconds=timings,totals=totals,storage_bytes=storage,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
def main():
    a=argparse.ArgumentParser();a.add_argument('--make-plan',action='store_true');a.add_argument('--repeat',action='store_true');arg=a.parse_args()
    source=load_points(RUN/'source.jsonl');qs=load(RUN/'questions.json')
    if arg.make_plan:make_plan(source,qs);return
    rows,meta=run(source,qs,load(RUN/'mutations.json'))
    (RUN/('repeat.json.xz' if arg.repeat else 'receipts.json.xz')).write_bytes(lzma.compress(json.dumps(rows,sort_keys=True,separators=(',',':')).encode(),preset=9))
    dump(RUN/('repeat-timing.json' if arg.repeat else 'timing.json'),meta)
if __name__=='__main__':main()
