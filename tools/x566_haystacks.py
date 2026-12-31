"""Read inert pinned metadata only; identify shared trajectory exposure."""
import argparse, hashlib, json, resource, time
from collections import Counter, defaultdict
from pathlib import Path

PINS={
 'questions.jsonl':(286186,'0a3ae5ebea938c24d7800e1e0b0828e08ae1646f939a53853b2b8cdc08e292b7'),
 'haystacks/lme_v2_small.json':(822632,'9b5301defb23a088a5f06e45ff8d5f35e569d78305a66d492046a9fff9b46593'),
 'haystacks/lme_v2_medium.json':(4054244,'4756d5126347f0d18f045bb6c47b08cb3b23e9db24386cc48a9b2879e7969b59')}
def unique_keys(pairs):
    obj={}
    for k,v in pairs:
        if k in obj: raise ValueError('duplicate JSON key')
        obj[k]=v
    return obj
def parse(raw):
    return json.loads(raw,object_pairs_hook=unique_keys)
def verify(raw,pin):
    if len(raw)!=pin[0] or hashlib.sha256(raw).hexdigest()!=pin[1]:
        raise ValueError('source pin')
def read(root,path):
    raw=(root/path).read_bytes();verify(raw,PINS[path]);return raw
def load_questions(raw):
    rows={}
    for line in raw.splitlines():
        row=parse(line);qid=row['id']
        if not isinstance(qid,str) or qid in rows: raise ValueError('question identity')
        rows[qid]=(row['domain'],row['environment'],row['question_type'],row['image'] is None)
    return rows
def validate_maps(m,ids):
    if not isinstance(m,dict) or set(m)!=set(ids): raise ValueError('question coverage')
    for seq in m.values():
        if not isinstance(seq,list) or not seq or not all(isinstance(s,str) and s for s in seq) or len(set(seq))!=len(seq):
            raise ValueError('trajectory list')
def split(q):
    return int(hashlib.sha256(q.encode()).hexdigest(),16)%2
def scope_stats(mapping):
    inverted=defaultdict(list);parent={q:q for q in mapping}
    def find(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]];a=parent[a]
        return a
    overlaps=set()
    for q,seq in mapping.items():
        for traj in seq:
            for other in inverted[traj]:
                overlaps.add(tuple(sorted((q,other))))
            inverted[traj].append(q)
    # Inverted index joins all occurrences of each trajectory.
    for qs in inverted.values():
        base=qs[0]
        for q in qs[1:]:
            parent[find(q)]=find(base)
    components=defaultdict(list)
    for q in mapping: components[find(q)].append(q)
    canonical=sorted(sorted(v) for v in components.values())
    train={q for q in mapping if split(q)==0};test=set(mapping)-train
    trainids=set(t for q in train for t in mapping[q]);testids=set(t for q in test for t in mapping[q])
    return dict(questions=len(mapping),ordered_lists=len({tuple(s) for s in mapping.values()}),
                trajectory_sets=len({frozenset(s) for s in mapping.values()}),trajectory_ids=len(inverted),
                overlap_edges=len(overlaps),component_sizes=sorted(map(len,canonical),reverse=True),
                component_digest=hashlib.sha256(json.dumps(canonical,separators=(',',':')).encode()).hexdigest(),
                train_questions=len(train),test_questions=len(test),train_trajectories=len(trainids),test_trajectories=len(testids),
                shared_trajectories=len(trainids&testids),test_questions_exposed=sum(bool(set(mapping[q])&trainids) for q in test),
                min_list=min(map(len,mapping.values())),max_list=max(map(len,mapping.values())))
def reject(fn):
    try:fn()
    except ValueError:return True
    return False
def mutations(raw,pin):
    sample={'a':['t1','t2'],'b':['t3']}
    m=[
     lambda:validate_maps(dict(sample,c=['t4']),sample),
     lambda:validate_maps({'a':['t1']},sample),
     lambda:validate_maps(dict(sample,a=['t1','t1']),sample),
     lambda:validate_maps(dict(sample,a=[]),sample),
     lambda:verify(raw[:-1]+bytes([raw[-1]^1]),pin),
     lambda:parse(b'{"a":["t1"],"a":["t2"]}')]
    return [reject(fn) for fn in m]
def main(root,reverse):
    start=time.process_time();wall=time.perf_counter()
    qraw=read(root,'questions.jsonl');questions=load_questions(qraw)
    if len(questions)!=451:raise ValueError('count')
    cohort={q for q,(d,e,ty,noimg) in questions.items() if d=='enterprise' and ty in ('dynamic-environment','dynamic-environment-abs') and noimg}
    results={}
    for tier in ('small','medium'):
        m=parse(read(root,f'haystacks/lme_v2_{tier}.json'));validate_maps(m,questions)
        if reverse:m=dict(reversed(list(m.items())))
        by_domain={d:set(t for q,seq in m.items() if questions[q][0]==d for t in seq) for d in ('web','enterprise')}
        results[tier]=dict(all=scope_stats(m),enterprise_dynamic=scope_stats({q:s for q,s in m.items() if q in cohort}),cross_domain_trajectories=len(by_domain['web']&by_domain['enterprise']))
    return dict(results=results,groups=dict(Counter('|'.join((d,e,ty,str(noimg))) for d,e,ty,noimg in questions.values())),
                controls=mutations(qraw,PINS['questions.jsonl']),cpu=time.process_time()-start,wall=time.perf_counter()-wall,
                rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('root',type=Path);ap.add_argument('order',choices=['forward','reverse']);a=ap.parse_args()
    print(json.dumps(main(a.root,a.order=='reverse'),sort_keys=True))
