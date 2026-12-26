"""Independently reconstruct title graph, frozen linear score and HotpotQA coordinate outcomes."""
import argparse,collections,copy,gzip,hashlib,json,math,pathlib,re,resource,time
import pyarrow.parquet as pq
from tools.x200_audit import expected_scores
from tools.x199_audit import words
ROOT=pathlib.Path(__file__).resolve().parents[1];TYPES=('flat','title','numeric','rich','graph','diverse');BUDGETS=(1024,2048)
def sha(x):return hashlib.sha256(x).hexdigest()
def adapt(row):
    titles=row['context']['title'];sentences=row['context']['sentences'];assert len(titles)==len(sentences)
    return {'full_text':[dict(section_name=titles[i],paragraphs=sentences[i]) for i in range(len(titles))]}
def ts(s):return tuple(re.findall('[a-z0-9]+',s.casefold()))
def graph(p,heading):
    ranked=sorted([k for k,v in heading.items() if v>0],key=lambda k:(-heading[k],k));anc=[]
    for k in ranked:
        if all(x[0]!=k[0] for x in anc):anc.append(k)
        if len(anc)==3:break
    titles=[s['section_name'] for s in p['full_text']];norms=list(map(ts,titles));unique=collections.Counter(norms);edges=[];strength={};n=0
    den=max(heading.values(),default=0) or 1.
    for k in anc:
        s=ts(p['full_text'][k[0]]['paragraphs'][k[1]])
        for j,a in enumerate(norms):
            if j==k[0] or len(' '.join(a))<3 or not words(titles[j]) or unique[a]!=1: continue
            n+=1
            if any(s[t:t+len(a)]==a for t in range(len(s)-len(a)+1)):
                edges.append([list(k),j]);strength[j]=max(strength.get(j,0.),heading[k]/den)
    g={k:v/den+.25*strength.get(k[0],0.) for k,v in heading.items()}
    return g,anc+[k for k in ranked if k not in anc],dict(anchors=[list(k) for k in anc],edges=edges,title_tests=n)
def source_expected(row,models):
    p=adapt(row);units,cost,mapping,exp=expected_scores(p,row['question'],models);exp['title']=exp.pop('heading');g,d,links=graph(p,exp['title']);exp['graph']=g
    return p,units,cost,exp,d,links
def verify(z,rid,units,cost,exp,d,links):
    assert z['id']==rid and z['links']==links and set(z['policies'])==set(TYPES)
    keys=sorted(units);assert z['keys']==[list(k) for k in keys];out={}
    for nm in TYPES:
        p=z['policies'][nm]
        if nm=='diverse':order=d;assert 'scores' not in p
        else:
            vals=p['scores'];assert len(vals)==len(keys);v=dict(zip(keys,vals))
            for k,x in v.items():assert math.isfinite(x) and abs(x-exp[nm][k])<1e-8
            order=sorted((k for k,x in v.items() if nm in ('numeric','rich') or x>0),key=lambda k:(-v[k],k))
        out[nm]={}
        for b in BUDGETS:
            left=b;selected=[]
            for k in order:
                if cost[k]<=left:selected.append(k);left-=cost[k]
            q=p['budgets'][str(b)];assert q['bytes']==b-left and q['ids']==[list(k) for k in selected]
            out[nm][b]=selected
    return out
def gold(row,units,census):
    names=row['context']['title'];facts=row['supporting_facts'];assert len(facts['title'])==len(facts['sent_id'])
    ret=set();invalid=False;census['annotated_facts']+=len(facts['title'])
    for t,n in zip(facts['title'],facts['sent_id']):
        matches=[(i,n) for i,x in enumerate(names) if x==t and (i,n) in units]
        if names.count(t)!=1 or len(matches)!=1:
            invalid=True;census['unmappable_facts']+=1
        else:ret.add(matches[0])
    census['duplicate_gold_facts']+=len(facts['title'])-len(ret) if not invalid else 0
    if invalid or not ret:return None
    return ret
def main():
    p=argparse.ArgumentParser()
    for n in ('source','model','first','repeat','output'):p.add_argument(n,type=pathlib.Path)
    a=p.parse_args();t0=time.perf_counter();pin=json.loads((ROOT/'runs/X201-heldout-001/source-manifest.json').read_text())
    for k,v in pin['hashes'].items():assert sha((a.source/k).read_bytes())==v
    mod=a.model.read_bytes();assert sha(mod)==pin['x200_model_sha256'];models=json.loads(mod)['models'];timings=[json.loads((d/'timing.json').read_text()) for d in (a.first,a.repeat)]
    digest=hashlib.sha256();census=collections.Counter();counts=collections.Counter();metrics=collections.defaultdict(collections.Counter);paired=collections.defaultdict(collections.Counter);strata=collections.defaultdict(collections.Counter);controls=0;checks=0;seen=set();nscore=0
    pf=pq.ParquetFile(a.source/'validation.parquet')
    with gzip.open(a.first/'receipts.jsonl.gz','rb') as f,gzip.open(a.repeat/'receipts.jsonl.gz','rb') as rep:
        for batch in pf.iter_batches(batch_size=64):
            for r in batch.to_pylist():
                x=f.readline();assert x and x==rep.readline();digest.update(x);z=json.loads(x);rid=r['id'];assert rid not in seen;seen.add(rid)
                paper,units,cost,exp,d,links=source_expected(r,models);sel=verify(z,rid,units,cost,exp,d,links);nscore+=len(units)*5
                counts.update(questions=1,candidates=len(units),title_tests=links['title_tests'],matched_edges=len(links['edges']),graph_active=int(bool(links['edges'])))
                if controls==0 and len(units)>=2 and z['policies']['graph']['budgets']['1024']['ids']:
                    for i in range(6):
                        y=copy.deepcopy(z)
                        if i==0:y['id']='bad'
                        elif i==1:y['keys'][0]=[-1,-1]
                        elif i==2:y['policies']['rich']['scores'][0]+=1
                        elif i==3:y['links']['edges'].append([[0,0],-1])
                        elif i==4:y['policies']['graph']['budgets']['1024']['bytes']+=1
                        elif i==5:y['policies']['graph']['budgets']['1024']['ids'].pop()
                        try:verify(y,rid,units,cost,exp,d,links)
                        except AssertionError:controls+=1
                        else:raise AssertionError('bad receipt accepted')
                ref=gold(r,units,census);census.update(questions=1,eligible=int(bool(ref)),unmappable_questions=int(not ref));typ=r['type'];docs={i for i,j in ref} if ref else set();groups=[typ,'all','multi_doc' if len(docs)>1 else 'single_doc','graph_active' if links['edges'] else 'graph_inactive']
                out={}
                for nm in TYPES:
                    for b in BUDGETS:
                        selected=set(sel[nm][b]);byte=sum(cost[k] for k in selected);m=metrics[nm,b];m.update(questions=1,bytes=byte,units=len(selected),eligible=int(bool(ref)))
                        if ref:
                            complete=int(ref<=selected);covers=int(docs<={i for i,j in selected});overlap=len(ref&selected);possible=sum(cost[k] for k in ref)<=b;assert not complete or possible
                            m.update(complete=complete,all_gold_docs=covers,f1=2*overlap/(len(ref)+len(selected)),oracle=int(possible));out[nm,b]=complete
                            for g in groups:strata[nm,b,g].update(eligible=1,complete=complete,all_gold_docs=covers)
                        checks+=1
                if ref:
                    for nm in TYPES:
                        for b in BUDGETS:
                            pp=out[nm,b];bb=out['title',b];paired[nm,b].update(win=int(pp>bb),loss=int(pp<bb),tie=int(pp==bb))
            assert time.perf_counter()-t0<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
        assert not f.readline() and not rep.readline()
    assert len(seen)==7405 and controls==6
    assert all(t['receipt_sha256']==digest.hexdigest() and t['counts']==dict(counts) and t['model_sha256']==sha(mod) for t in timings)
    out={}
    for nm in TYPES:
        out[nm]={}
        for b in BUDGETS:
            m=metrics[nm,b];n=m['eligible'];out[nm][str(b)]={**m,'complete_rate':m['complete']/n,'mean_f1':m['f1']/n,'doc_complete_rate':m['all_gold_docs']/n,'paired_vs_title':dict(paired[nm,b]),'strata':{g:{**s,'complete_rate':s['complete']/s['eligible']} for (pol,bb,g),s in strata.items() if (pol,bb)==(nm,b)}}
    g=out['graph']['1024'];b=out['title']['1024'];gates=dict(gain=g['complete_rate']>=b['complete_rate']+.05,bytes=g['bytes']<=1.1*b['bytes'],bridge=g['strata']['bridge']['complete_rate']>=b['strata']['bridge']['complete_rate']-.02,audit=True)
    z=dict(gates=gates,gate_pass=all(gates.values()),metrics=out,counts=dict(counts),census=dict(census),verified_scores=nscore,verified_policy_budgets=checks,corruptions_rejected=controls,repeat_exact=True,receipt_sha256=digest.hexdigest(),model_sha256=sha(mod),audit_s=time.perf_counter()-t0,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    a.output.write_text(json.dumps(z,indent=2,sort_keys=True)+'\n');print(json.dumps({k:z[k] for k in ('gates','counts','census','verified_scores','verified_policy_budgets','audit_s')},indent=2),flush=True)
if __name__=='__main__':main()
