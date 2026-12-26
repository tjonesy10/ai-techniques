"""Independent paragraph-coordinate, frozen linear score and graph propagation verifier."""
import argparse,collections,copy,gzip,hashlib,json,math,pathlib,resource,time
from tools.x200_audit import expected_scores
from tools.x201_audit import graph,ts
from tools.x199_audit import words
ROOT=pathlib.Path(__file__).resolve().parents[1];TYPES=('flat','title','numeric','rich','graph1','graph2','diverse','hybrid1','hybrid2');BUDGETS=(4096,8192)
def sha(b):return hashlib.sha256(b).hexdigest()
def adapt(row):
    names=list(dict.fromkeys(c['wikipedia_title'] for c in row['contexts']));sections=[];mapping={}
    for j,n in enumerate(names):
        ids=[i for i,c in enumerate(row['contexts']) if c['wikipedia_title']==n];sections.append({'section_name':n,'paragraphs':[row['contexts'][i]['paragraph_text'] for i in ids]})
        for u,i in enumerate(ids):mapping[j,u]=i
    return {'full_text':sections},mapping
def expected(row,model):
    p,mapping=adapt(row);units,cost,_,x=expected_scores(p,row['question_text'],model);x['title']=x.pop('heading')
    g,div,l1=graph(p,x['title']);x['graph1']=g;b=x['title'];den=max(b.values(),default=0) or 1.;incoming={}
    for k,j in l1['edges']:incoming[j]=max(incoming.get(j,0.),b[tuple(k)]/den)
    combined=dict(incoming);anc={k[0] for k in l1['anchors']};titles=[s['section_name'] for s in p['full_text']];phr=list(map(ts,titles));tot=collections.Counter(phr);edges=[];tests=0;new=set()
    for j,strength in sorted(incoming.items()):
        candidates=sorted((k for k in units if k[0]==j),key=lambda k:(-b[k],k))
        if not candidates:continue
        k=candidates[0];seq=ts(units[k][1])
        for target,wordlist in enumerate(phr):
            if target==j or target in anc or len(' '.join(wordlist))<3 or not words(titles[target]) or tot[wordlist]!=1:continue
            tests+=1
            if any(seq[a:a+len(wordlist)]==wordlist for a in range(len(seq)-len(wordlist)+1)):
                edges.append([list(k),target]);new.add(target);combined[target]=max(combined.get(target,0.),strength*.5)
    l2={'edges':edges,'title_tests':tests,'new_reached':len(new-set(incoming))}
    x['graph2']={k:v/den+.25*combined.get(k[0],0.) for k,v in b.items()}
    for nm,strength in [('hybrid1',incoming),('hybrid2',combined)]:
        x[nm]={k:1/(1+math.exp(-round(v,10)))+.25*strength.get(k[0],0.) for k,v in x['numeric'].items()}
    return units,cost,mapping,x,div,l1,l2
def verify(z,rid,units,cost,mapping,x,div,l1,l2):
    keys=sorted(units);assert z['id']==rid and z['keys']==[mapping[k] for k in keys] and z['links1']==l1 and z['links2']==l2 and set(z['policies'])==set(TYPES)
    result={}
    for nm in TYPES:
        p=z['policies'][nm]
        if nm=='diverse':order=div;assert 'scores' not in p
        else:
            assert len(p['scores'])==len(keys);v=dict(zip(keys,p['scores']))
            for k,a in v.items():assert math.isfinite(a) and abs(a-x[nm][k])<1e-8
            order=sorted((k for k,a in v.items() if nm in ('numeric','rich','hybrid1','hybrid2') or a>0),key=lambda k:(-v[k],k))
        result[nm]={}
        for bs in BUDGETS:
            left=bs;ids=[]
            for k in order:
                if cost[k]<=left:ids.append(mapping[k]);left-=cost[k]
            stored=p['budgets'][str(bs)];assert stored['ids']==ids and stored['bytes']==bs-left
            result[nm][bs]=ids
    return result
def main():
    p=argparse.ArgumentParser()
    for n in ('source','model','first','repeat','output'):p.add_argument(n,type=pathlib.Path)
    a=p.parse_args();start=time.perf_counter();pin=json.loads((ROOT/'runs/X203-heldout-001/source-manifest.json').read_text())
    for k,v in pin['hashes'].items():assert sha((a.source/k).read_bytes())==v
    mod=a.model.read_bytes();assert sha(mod)==pin['x200_model_sha256'];models=json.loads(mod)['models']
    timings=[json.loads((d/'timing.json').read_text()) for d in (a.first,a.repeat)];h=hashlib.sha256()
    counts=collections.Counter();cen=collections.Counter();metrics=collections.defaultdict(collections.Counter);strata=collections.defaultdict(collections.Counter);pc=collections.defaultdict(collections.Counter);controls=0;checks=0;nscores=0;seen=set()
    with (a.source/'musique_ans_dev.jsonl').open() as inp,gzip.open(a.first/'receipts.jsonl.gz','rb') as f,gzip.open(a.repeat/'receipts.jsonl.gz','rb') as g:
        for line in inp:
            r=json.loads(line);rid=r['id'];assert rid not in seen;seen.add(rid)
            a1=f.readline();assert a1 and a1==g.readline();h.update(a1);z=json.loads(a1)
            units,cost,mapping,x,div,l1,l2=expected(r,models);sel=verify(z,rid,units,cost,mapping,x,div,l1,l2);nscores+=len(units)*8
            counts.update(questions=1,candidates=len(units),first_tests=l1['title_tests'],first_edges=len(l1['edges']),first_active=int(bool(l1['edges'])),second_tests=l2['title_tests'],second_edges=len(l2['edges']),second_new_reached=l2['new_reached'],second_active=int(bool(l2['edges'])))
            if not controls and len(units)>=2 and z['policies']['hybrid2']['budgets']['4096']['ids']:
                for i in range(6):
                    w=copy.deepcopy(z)
                    if i==0:w['id']='bad'
                    elif i==1:w['keys'][0]=-1
                    elif i==2:w['policies']['numeric']['scores'][0]+=2
                    elif i==3:w['links2']['edges'].append([[0,0],-1])
                    elif i==4:w['policies']['hybrid2']['budgets']['4096']['bytes']+=1
                    elif i==5:w['policies']['hybrid2']['budgets']['4096']['ids'].pop()
                    try:verify(w,rid,units,cost,mapping,x,div,l1,l2)
                    except AssertionError:controls+=1
                    else:raise AssertionError('corruption accepted')
            gold={i for i,c in enumerate(r['contexts']) if c['is_supporting']};costs={mapping[k]:v for k,v in cost.items()};eligible=bool(gold) and gold<=set(costs)
            cen.update(questions=1,eligible=int(eligible),unmappable_questions=int(not eligible),annotated_support=len(gold),answerable=int(r['answerable']))
            groups=[str(len(r['decomposed_instances']))+'_hop','3plus' if len(r['decomposed_instances'])>=3 else 'two_or_less','multi_doc' if len({r['contexts'][i]['wikipedia_title'] for i in gold})>=2 else 'single_doc','graph_active' if l1['edges'] else 'graph_inactive','second_new' if l2['new_reached'] else 'no_new_second']
            result={}
            for nm in TYPES:
                for bs in BUDGETS:
                    ids=set(sel[nm][bs]);m=metrics[nm,bs];m.update(questions=1,bytes=sum(costs[i] for i in ids),units=len(ids),eligible=int(eligible))
                    if eligible:
                        complete=int(gold<=ids);overlap=len(ids&gold);possible=sum(costs[i] for i in gold)<=bs;assert not complete or possible
                        m.update(complete=complete,f1=2*overlap/(len(ids)+len(gold)),gold_found=overlap,gold_total=len(gold),oracle=int(possible));result[nm,bs]=complete
                        for k in groups:strata[nm,bs,k].update(eligible=1,complete=complete)
                    checks+=1
            if eligible:
                for bs in BUDGETS:
                    for bas in ('numeric','graph1','graph2','title'):
                        for nm in TYPES:
                            aa=result[nm,bs];bb=result[bas,bs];pc[nm,bs,bas].update(win=int(aa>bb),loss=int(aa<bb),tie=int(aa==bb))
            assert time.perf_counter()-start<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
        assert not f.readline() and not g.readline()
    assert len(seen)==2417 and controls==6 and all(t['counts']==dict(counts) and t['receipt_sha256']==h.hexdigest() and t['model_sha256']==sha(mod) for t in timings)
    out={}
    for nm in TYPES:
        out[nm]={}
        for bs in BUDGETS:
            m=metrics[nm,bs];n=m['eligible'];out[nm][str(bs)]={**m,'complete_rate':m['complete']/n,'mean_f1':m['f1']/n,'gold_recall':m['gold_found']/m['gold_total'],'strata':{k:{**v,'complete_rate':v['complete']/v['eligible']} for (q,b,k),v in strata.items() if (q,b)==(nm,bs)},'paired':{bas:dict(pc[nm,bs,bas]) for bas in ('numeric','graph1','graph2','title')}}
    best=max(('numeric','graph1','graph2'),key=lambda nm:out[nm]['4096']['complete']);b=out[best]['4096'];c=out['hybrid2']['4096']
    gates=dict(gain=c['complete_rate']>=b['complete_rate']+.03,bytes=c['bytes']<=1.1*b['bytes'],multi=c['strata']['3plus']['complete_rate']>=b['strata']['3plus']['complete_rate']-.02,audit=True)
    ret=dict(gates=gates,gate_pass=all(gates.values()),best_component=best,metrics=out,counts=dict(counts),census=dict(cen),verified_scores=nscores,verified_policy_budgets=checks,corruptions_rejected=controls,repeat_exact=True,model_sha256=sha(mod),receipt_sha256=h.hexdigest(),audit_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    a.output.write_text(json.dumps(ret,indent=2,sort_keys=True)+'\n');print(json.dumps({k:ret[k] for k in ('gates','best_component','counts','census','verified_scores','verified_policy_budgets','audit_s')},indent=2),flush=True)
if __name__=='__main__':main()
