"""Independent pairwise graph construction; no imports of candidate."""
import hashlib,json,time,sys
from pathlib import Path
from collections import deque

def inspect(m):
    sets={q:set(v) for q,v in m.items()}
    keys=sorted(m)
    graph={q:set() for q in keys};edges=0
    for i,q in enumerate(keys):
        for p in keys[:i]:
            if not sets[p].isdisjoint(sets[q]):
                graph[q].add(p);graph[p].add(q);edges+=1
    unseen=set(keys);parts=[]
    while unseen:
        q=min(unseen);unseen.remove(q);front=deque([q]);part=[q]
        while front:
            p=front.popleft()
            for n in graph[p]&unseen:
                unseen.remove(n);front.append(n);part.append(n)
        parts.append(sorted(part))
    # SHA256 parity is last hex digit parity; independently compute exposure.
    tr=[q for q in keys if hashlib.sha256(q.encode()).hexdigest()[-1] in '02468ace']
    te=sorted(set(keys)-set(tr))
    left=set().union(*(sets[q] for q in tr));right=set().union(*(sets[q] for q in te))
    return dict(questions=len(keys),ordered_lists=len(set(map(tuple,m.values()))),
        trajectory_sets=len(set(map(frozenset,sets.values()))),trajectory_ids=len(left|right),
        overlap_edges=edges,component_sizes=sorted(map(len,parts),reverse=True),
        component_digest=hashlib.sha256(json.dumps(sorted(parts),separators=(',',':')).encode()).hexdigest(),
        train_questions=len(tr),test_questions=len(te),train_trajectories=len(left),test_trajectories=len(right),
        shared_trajectories=len(left&right),test_questions_exposed=sum(not sets[q].isdisjoint(left) for q in te),
        min_list=min(map(len,m.values())),max_list=max(map(len,m.values())))
def main(root,results):
    start=time.process_time();wall=time.perf_counter()
    metadata={}
    for line in (root/'questions.jsonl').read_text().splitlines():
        q=json.loads(line);metadata[q['id']]=q['domain'],q['question_type'],q['image'] is None
    out={}
    for tier in ['small','medium']:
        m=json.loads((root/f'haystacks/lme_v2_{tier}.json').read_text())
        assert set(m)==set(metadata)
        assert all(v and len(set(v))==len(v) for v in m.values())
        subset={k:v for k,v in m.items() if metadata[k] in [('enterprise','dynamic-environment',True),('enterprise','dynamic-environment-abs',True)]}
        web=set().union(*(set(v) for k,v in m.items() if metadata[k][0]=='web'))
        ent=set().union(*(set(v) for k,v in m.items() if metadata[k][0]=='enterprise'))
        out[tier]=dict(all=inspect(m),enterprise_dynamic=inspect(subset),cross_domain_trajectories=len(web&ent))
    assert all(r['results']==out and r['controls']==[True]*6 for r in results)
    assert results[0]['groups']==results[1]['groups']
    return dict(results=out,replay=[{k:v for k,v in r.items() if k not in ('results','groups')} for r in results],groups=results[0]['groups'],audit_cpu=time.process_time()-start,audit_wall=time.perf_counter()-wall,gates=[True]*6)
if __name__=='__main__':
    print(json.dumps(main(Path(sys.argv[1]),[json.loads(Path(p).read_text()) for p in sys.argv[2:]]),indent=2,sort_keys=True))
