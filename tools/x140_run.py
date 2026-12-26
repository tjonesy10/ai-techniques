"""Source-backed exact/approximate hierarchy on public conversation histories."""
import argparse,collections,hashlib,json,math,pathlib,re,resource,time
PATS=re.compile(r'[a-z0-9]+')
SHA='d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442'
TYPES=('knowledge-update','temporal-reasoning','multi-session')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def words(s):return PATS.findall(s.lower())
def pick(data,old,older,newer):
    assert sha(data)==SHA
    assert [sha(p) for p in (old,older,newer)]==['73b019488edb9e2407096a158e29564652b8160f6b296d886213121cc212a31c','03ede04a01db140a45ac59f3c802e2626081540bf168f728894d2cc4a2c60b4c','b193a9f4ec1f59aa591f44e321ec769f3895afe3c0b70a44488df111ba939ddc']
    excluded={r['question_id'] for r in read(old)}
    for p in (older,newer):excluded.update(json.loads(x)['qid'] for x in p.read_text().splitlines() if x)
    rows=read(data);out=[];count={}
    for typ in TYPES:
        eligible=[r for r in rows if r['question_type']==typ and r['question_id'] not in excluded and not r['question_id'].endswith('_abs') and r['answer_session_ids'] and set(r['answer_session_ids'])<=set(r['haystack_session_ids'])]
        eligible.sort(key=lambda r:(hashlib.sha256(('X140:'+r['question_id']).encode()).hexdigest(),r['question_id']))
        count[typ]=len(eligible);assert len(eligible)>=12;out.extend(eligible[:12])
    return out,count
def build(r):
    texts=[' '.join(t['content'] for t in sess) for sess in r['haystack_sessions']]
    bags=[collections.Counter(words(s)) for s in texts];df=collections.Counter()
    for b in bags:df.update(b.keys())
    n=len(bags);avg=sum(sum(b.values()) for b in bags)/n
    weights=[]
    for b in bags:
        denom=1.2*(.25+.75*sum(b.values())/avg)
        weights.append({w:math.log(1+(n-df[w]+.5)/(df[w]+.5))*2.2*c/(c+denom) for w,c in b.items()})
    return texts,weights
def rank(ids,scores,limit=10):
    best={}
    for i,v in scores.items():best[ids[i]]=max(best.get(ids[i],-math.inf),v)
    return sorted(best,key=lambda id:(-best[id],id))[:limit],best
def measures(gold,ids,scores,candidates,lookups,leaves,groups,elapsed):
    ranked,_=rank(ids,scores);g=set(gold)
    return dict(rank=ranked,candidates=sorted({ids[i] for i in candidates}),lookup=lookups,leaves=leaves,groups=groups,metrics={str(k):dict(recall=len(g&set(ranked[:k]))/len(g),all=int(g<=set(ranked[:k]))) for k in (5,10)},candidate_recall=len(g&{ids[i] for i in candidates})/len(g))
def one(r):
    ids=r['haystack_session_ids'];gold=r['answer_session_ids'];q=sorted(set(words(r['question'])));n=len(ids);tim={}
    t=time.perf_counter();texts,w=build(r);tim['base_build_s']=time.perf_counter()-t
    score=lambda i:sum(w[i].get(term,0.) for term in q)
    res={}
    t=time.perf_counter();s={i:score(i) for i in range(n)};res['scan']=measures(gold,ids,s,s,n*len(q),n,0,0);tim['scan_s']=time.perf_counter()-t
    t=time.perf_counter();post=collections.defaultdict(list)
    for i,ws in enumerate(w):
        for term,val in ws.items():post[term].append((i,val))
    tim['postings_build_s']=time.perf_counter()-t
    t=time.perf_counter();v=[0.]*n;look=len(q)
    for term in q:
        for i,val in post.get(term,[]):v[i]+=val;look+=1
    d=dict(enumerate(v));res['postings']=measures(gold,ids,d,d,look,n,0,0);tim['postings_s']=time.perf_counter()-t
    t=time.perf_counter();groups=[list(range(j,min(j+8,n))) for j in range(0,n,8)];maxima=[];summaries=[]
    for group in groups:
        mx={};sums=collections.defaultdict(float)
        for i in group:
            for k,value in w[i].items():mx[k]=max(mx.get(k,0.),value);sums[k]+=value
        maxima.append(mx);summaries.append({k:sums[k] for k in sorted(sums,key=lambda k:(-sums[k],k))[:48]})
    tim['group_build_s']=time.perf_counter()-t
    t=time.perf_counter();key_scores=[sum(summary.get(k,0.) for k in q) for summary in summaries]
    group_order=sorted(range(len(groups)),key=lambda i:(-key_scores[i],i));chosen=group_order[:2];candidates={i for g in chosen for i in groups[g]};v={i:score(i) for i in sorted(candidates)}
    res['gist']=measures(gold,ids,v,candidates,(len(groups)+len(candidates))*len(q),len(candidates),len(chosen),0);tim['gist_s']=time.perf_counter()-t
    t=time.perf_counter();bounds=[sum(mx.get(k,0.) for k in q) for mx in maxima];order=sorted(range(len(groups)),key=lambda i:(-bounds[i],i));visited=[];v={}
    for g in order:
        ranks,best=rank(ids,v)
        if len(ranks)>=10 and bounds[g]<best[ranks[-1]]:break
        visited.append(g)
        for i in groups[g]:v[i]=score(i)
    res['bounded']=measures(gold,ids,v,v,(len(groups)+len(v))*len(q),len(v),len(visited),0);tim['bounded_s']=time.perf_counter()-t
    t=time.perf_counter();prefix=[{term:w[i][term] for term in set(words(' '.join(s.split()[:96])))} for i,s in enumerate(texts)];tim['prefix_build_s']=time.perf_counter()-t
    t=time.perf_counter();p=[sum(prefix[i].get(k,0.) for k in q) for i in range(n)];leaf=sorted(range(n),key=lambda i:(-p[i],i))[:4];union=candidates|set(leaf);v={i:score(i) for i in sorted(union)}
    res['fallback']=measures(gold,ids,v,union,(len(groups)+n+len(union))*len(q),len(union),len(chosen),0);tim['fallback_s']=time.perf_counter()-t
    assert res['scan']['rank']==res['postings']['rank']==res['bounded']['rank']
    return dict(id=r['question_id'],type=r['question_type'],n=n,query_terms=len(q),index=dict(leaf=sum(map(len,w)),postings=sum(map(len,post.values())),bound=sum(map(len,maxima)),gist=sum(map(len,summaries)),prefix=sum(map(len,prefix))),methods=res,group_order=group_order,bounds=bounds,visited=visited,leaf_prefix=leaf),tim
def summary(rows):
    out={}
    for m in ('scan','postings','gist','bounded','fallback'):
        a=[r['methods'][m] for r in rows];out[m]=dict(lookup=sum(x['lookup'] for x in a),leaves=sum(x['leaves'] for x in a),groups=sum(x['groups'] for x in a),candidate_recall=sum(x['candidate_recall'] for x in a)/len(a),metrics={str(k):dict(recall=sum(x['metrics'][str(k)]['recall'] for x in a)/len(a),all=sum(x['metrics'][str(k)]['all'] for x in a)) for k in (5,10)})
    base=out['scan'];flat=out['postings'];g={'bounded_exact':all(r['methods']['bounded']['rank']==r['methods']['postings']['rank'] for r in rows),'bounded_lookup':out['bounded']['lookup']<=.75*base['lookup']}
    for m in ('gist','fallback'):
        a=out[m];g[m]=a['metrics']['5']['recall']>=flat['metrics']['5']['recall']-.05 and a['metrics']['5']['all']>=flat['metrics']['5']['all']-2 and a['leaves']<=.6*base['leaves'] and a['lookup']<base['lookup']
    return out,g
def main(data,old,older,newer,out):
    t=time.perf_counter();cases,count=pick(data,old,older,newer);prep=time.perf_counter()-t;rows=[];tim=collections.Counter()
    for r in cases:
        row,ts=one(r);rows.append(row);tim.update(ts)
    metrics,gates=summary(rows);result=dict(rows=rows,eligible=count,metrics=metrics,gates=gates,prior_hashes=[sha(p) for p in (old,older,newer)])
    out.mkdir(exist_ok=True,parents=True);(out/'receipt.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n')
    timing=dict(prep_s=prep,components=dict(tim),wall_s=time.perf_counter()-t,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/'timing.json').write_text(json.dumps(timing,indent=2)+'\n');print(json.dumps(dict(metrics=metrics,gates=gates,timing=timing),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('data','old','older','newer','out'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();main(a.data,a.old,a.older,a.newer,a.out)
