"""Independent source selection, BM25 recomputation and hierarchy-bound audit."""
import argparse,collections,copy,hashlib,json,math,pathlib,re,resource,time
HASHES=['d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442','73b019488edb9e2407096a158e29564652b8160f6b296d886213121cc212a31c','03ede04a01db140a45ac59f3c802e2626081540bf168f728894d2cc4a2c60b4c','b193a9f4ec1f59aa591f44e321ec769f3895afe3c0b70a44488df111ba939ddc']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def select(paths):
    assert [sha(p) for p in paths]==HASHES
    data,old,older,newer=paths
    seen={row['question_id'] for row in read(old)}
    for p in (older,newer):
        for l in p.read_text().splitlines():
            if l:seen.add(json.loads(l)['qid'])
    groups=collections.defaultdict(list)
    for r in read(data):
        if r['question_id'] in seen or r['question_id'].endswith('_abs'):continue
        if r['question_type'] not in ('knowledge-update','temporal-reasoning','multi-session'):continue
        if not r['answer_session_ids'] or any(i not in r['haystack_session_ids'] for i in r['answer_session_ids']):continue
        groups[r['question_type']].append(r)
    result=[];counts={}
    for typ in ('knowledge-update','temporal-reasoning','multi-session'):
        rows=groups[typ];counts[typ]=len(rows);assert len(rows)>=12
        result.extend(sorted(rows,key=lambda r:(hashlib.sha256(('X140:'+r['question_id']).encode()).hexdigest(),r['question_id']))[:12])
    return result,counts
def tok(s):return re.findall('[a-z0-9]+',s.lower())
def scores_for(r):
    docs=[' '.join(turn['content'] for turn in s) for s in r['haystack_sessions']]
    tokens=[tok(t) for t in docs];freq=[collections.Counter(t) for t in tokens];n=len(freq)
    avg=sum(map(len,tokens))/n
    df=collections.Counter(t for f in freq for t in f)
    vocab={t:math.log(1+(n-v+.5)/(v+.5)) for t,v in df.items()}
    def contribution(i,t):
        c=freq[i][t];return vocab.get(t,0.)*2.2*c/(c+1.2*(.25+.75*len(tokens[i])/avg))
    # Compute scores via direct formula, not precomputed candidate dictionaries.
    q=sorted(set(tok(r['question'])));direct=[sum(contribution(i,t) for t in q) for i in range(n)]
    group_ranges=[range(i,min(i+8,n)) for i in range(0,n,8)]
    bounds=[];summary_scores=[];gist_entries=bound_entries=0
    for gr in group_ranges:
        terms=set().union(*(freq[i] for i in gr))
        joint={t:sum(contribution(i,t) for i in gr) for t in terms}
        keys=sorted(terms,key=lambda t:(-joint[t],t))[:48]
        bounds.append(sum(max(contribution(i,t) for i in gr) for t in q))
        summary_scores.append(sum(joint.get(t,0.) if t in keys else 0. for t in q))
        gist_entries+=len(keys);bound_entries+=len(terms)
    order=sorted(range(len(group_ranges)),key=lambda i:(-summary_scores[i],i))
    short=set(i for g in order[:2] for i in group_ranges[g])
    pref=[set(tok(' '.join(d.split()[:96]))) for d in docs]
    prefscore=[sum(contribution(i,t) for t in q if t in pref[i]) for i in range(n)]
    leaf=sorted(range(n),key=lambda i:(-prefscore[i],i))[:4]
    ids=r['haystack_session_ids'];gold=set(r['answer_session_ids'])
    def ranks(candidates):
        best=collections.defaultdict(lambda:-math.inf)
        for i in candidates:best[ids[i]]=max(best[ids[i]],direct[i])
        return sorted(best,key=lambda id:(-best[id],id))[:10],best
    frontier=sorted(range(len(bounds)),key=lambda i:(-bounds[i],i));visited=[];evaluated=[]
    for g in frontier:
        ranked,best=ranks(evaluated)
        if len(ranked)==10 and bounds[g]<best[ranked[-1]]:break
        visited.append(g);evaluated.extend(group_ranges[g])
    full=set(range(n));union=short|set(leaf)
    cands={'scan':full,'postings':full,'bounded':set(evaluated),'gist':short,'fallback':union}
    lookup={'scan':n*len(q),'postings':len(q)+sum(df.get(t,0) for t in q),'bounded':(len(bounds)+len(evaluated))*len(q),'gist':(len(bounds)+len(short))*len(q),'fallback':(len(bounds)+n+len(union))*len(q)}
    out={}
    for m,c in cands.items():
        ranked,_=ranks(c);eligible={ids[i] for i in c}
        out[m]=dict(rank=ranked,candidates=sorted(eligible),lookup=lookup[m],leaves=len(c),groups=len(visited) if m=='bounded' else min(2,len(bounds)) if m in ('gist','fallback') else 0,metrics={str(k):dict(recall=len(set(ranked[:k])&gold)/len(gold),all=int(gold<=set(ranked[:k]))) for k in (5,10)},candidate_recall=len(gold&eligible)/len(gold))
    assert out['scan']['rank']==out['bounded']['rank']
    sizes=dict(leaf=sum(map(len,freq)),postings=sum(df.values()),bound=bound_entries,gist=gist_entries,prefix=sum(map(len,pref)))
    return dict(id=r['question_id'],type=r['question_type'],n=n,query_terms=len(q),index=sizes,methods=out,group_order=order,bounds=bounds,visited=visited,leaf_prefix=leaf)
def verify_row(a,b):
    assert set(a)==set(b)
    for k in a:
        if k=='bounds':
            assert len(a[k])==len(b[k]) and all(math.isclose(x,y,abs_tol=1e-10,rel_tol=1e-10) for x,y in zip(a[k],b[k]))
        else:assert a[k]==b[k],(a['id'],k)
def totals(rows):
    out={}
    for m in ('scan','postings','gist','bounded','fallback'):
        v=[x['methods'][m] for x in rows]
        out[m]={k:sum(x[k] for x in v) for k in ('lookup','leaves','groups')}
        out[m]['candidate_recall']=sum(x['candidate_recall'] for x in v)/len(v)
        out[m]['metrics']={}
        for k in ('5','10'):
            ma=[x['metrics'][k] for x in v]
            out[m]['metrics'][k]=dict(recall=sum(x['recall'] for x in ma)/len(ma),all=sum(x['all'] for x in ma))
    return out
def validate_summary(rows,receipt):
    output=totals(rows);assert output==receipt['metrics']
    f=output['postings'];s=output['scan']
    gates={'bounded_exact':all(x['methods']['bounded']['rank']==x['methods']['postings']['rank'] for x in rows),'bounded_lookup':output['bounded']['lookup']<=.75*s['lookup']}
    for m in ('gist','fallback'):
        a=output[m]
        gates[m]=(a['metrics']['5']['recall']>=f['metrics']['5']['recall']-.05 and a['metrics']['5']['all']>=f['metrics']['5']['all']-2 and a['leaves']<=.6*s['leaves'] and a['lookup']<s['lookup'])
    assert gates==receipt['gates'];return gates
def main(paths,out):
    t=time.perf_counter();cases,counts=select(paths);r=read(out/'receipt.json')
    assert r['eligible']==counts and r['prior_hashes']==HASHES[1:] and len(r['rows'])==len(cases)
    expected=[scores_for(c) for c in cases]
    for a,b in zip(expected,r['rows']):verify_row(a,b)
    gates=validate_summary(expected,r);controls={}
    for kind in ('wrong_id','altered_bound','missing_candidate','incorrect_rank','wrong_lookup','altered_aggregate'):
        if kind=='altered_aggregate':
            bad=copy.deepcopy(r);bad['metrics']['bounded']['leaves']+=1
            try:validate_summary(expected,bad);controls[kind]=False
            except AssertionError:controls[kind]=True
            continue
        bad=copy.deepcopy(r['rows'][0])
        if kind=='wrong_id':bad['id']='fake'
        elif kind=='altered_bound':bad['bounds'][0]+=1
        elif kind=='missing_candidate':bad['methods']['bounded']['candidates'].pop()
        elif kind=='incorrect_rank':bad['methods']['postings']['rank'].reverse()
        elif kind=='wrong_lookup':bad['methods']['gist']['lookup']+=1
        try:verify_row(expected[0],bad);controls[kind]=False
        except AssertionError:controls[kind]=True
    assert all(controls.values())
    result=dict(cases=len(cases),gates=gates,controls=controls,timing=dict(wall_s=time.perf_counter()-t,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('data','old','older','newer','out'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();main([a.data,a.old,a.older,a.newer],a.out)
