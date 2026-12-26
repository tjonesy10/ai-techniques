"""Independent reconstruction and exact text-reference matching for QASPER."""
import argparse,collections,copy,gzip,hashlib,json,math,pathlib,re,resource,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
STOP=set('a an the of in on for to from as by with and or is are was were be been being what which how much many did does do had has have it its that this these those at during between'.split())
TYPES=('flat','heading','hard','soft');BUDGETS=(4096,8192)
def sha(x):return hashlib.sha256(x).hexdigest()
def norm(t):return ' '.join(t.split())
def words(t):return [x for x in re.findall('[a-z0-9]+',t.casefold()) if x not in STOP]

def candidates(p):
    units={};sec={};cost={};mapping=collections.defaultdict(list)
    for s,section in enumerate(p['full_text']):
        h=section['section_name'] if section['section_name'] is not None else ''
        rest=[]
        for n,t in enumerate(section['paragraphs']):
            if norm(t):
                k=(s,n);units[k]=(h,t);cost[k]=len(h.encode())+len(t.encode())+2
                rest.append(t);mapping[norm(t)].append(k)
        if rest:sec[s]=h+'\n'+'\n'.join(rest)
    return units,sec,cost,mapping

def scores(query,texts,allowed=None):
    bags={i:collections.Counter(words(t)) for i,t in texts.items()}
    lengths={i:sum(b.values()) for i,b in bags.items()};avg=sum(lengths.values())/max(1,len(bags)) or 1.
    q=sorted(set(words(query)));idf={}
    for w in q:
        n=sum(w in b for b in bags.values())
        if n:idf[w]=math.log1p((len(bags)-n+.5)/(n+.5))
    result={}
    for i in bags if allowed is None else allowed:
        result[i]=sum(idf[w]*bags[i][w]*2.5/(bags[i][w]+1.5*(.25+.75*lengths[i]/avg)) for w in q if w in idf and w in bags[i])
    return result

def expected(query,units,sec,cost):
    raw={i:t for i,(_,t) in units.items()};headed={i:h+'\n'+t for i,(h,t) in units.items()}
    flat=scores(query,raw);head=scores(query,headed);section=scores(query,sec)
    top=sorted((k for k,v in section.items() if v>0),key=lambda k:(-section[k],k))[:3]
    hard={i:v for i,v in flat.items() if i[0] in top}
    mf=max(flat.values(),default=0) or 1.;ms=max(section.values(),default=0) or 1.
    soft={i:v/mf+.25*section[i[0]]/ms for i,v in flat.items()}
    result={}
    for policy,ss in [('flat',flat),('heading',head),('hard',hard),('soft',soft)]:
        ranks=sorted((i for i,v in ss.items() if v>0),key=lambda i:(-ss[i],i));bs={}
        for b in BUDGETS:
            selected=[];remaining=b
            for k in ranks:
                if cost[k]<=remaining:
                    selected.append(list(k));remaining-=cost[k]
            bs[str(b)]={'ids':selected,'bytes':b-remaining}
        result[policy]=dict(ranks=[dict(id=list(i),score=ss[i],bytes=cost[i]) for i in ranks],evaluated_paragraphs=len(ss),evaluated_sections=len(section) if policy in ('hard','soft') else 0,budgets=bs)
    return result

def validate(actual,pid,qid,exp):
    assert actual['paper']==pid and actual['question']==qid and set(actual['policies'])==set(exp)
    for p,v in exp.items():
        a=actual['policies'][p]
        assert a['evaluated_paragraphs']==v['evaluated_paragraphs'] and a['evaluated_sections']==v['evaluated_sections']
        assert a['budgets']==v['budgets'] and len(a['ranks'])==len(v['ranks'])
        for x,y in zip(a['ranks'],v['ranks'],strict=True):
            assert x['id']==y['id'] and x['bytes']==y['bytes'] and math.isfinite(x['score']) and abs(x['score']-y['score'])<1e-10

def references(q,mapping,census):
    refs=[];census['annotations']+=len(q['answers'])
    for answer in q['answers']:
        a=answer['answer']
        if a['unanswerable']:
            census['unanswerable_annotations']+=1;continue
        ev={norm(t) for t in a['evidence'] if norm(t)}
        if not ev:census['empty_positive_annotations']+=1;continue
        missing=ev-set(mapping)
        if missing:
            census['unmapped_positive_annotations']+=1
            census['unmapped_evidence_strings']+=len(missing)
            census['explicit_figure_refs']+=sum(t.startswith('FLOAT SELECTED:') for t in missing)
            continue
        refs.append(ev);census['mapped_positive_annotations']+=1
        census['ambiguous_evidence_strings']+=sum(len(mapping[t])>1 for t in ev)
    return refs

def outcome(selected,refs):
    if not refs:return None
    overlaps=[len(r&selected) for r in refs]
    return dict(complete=int(any(r<=selected for r in refs)),all_complete=int(all(r<=selected for r in refs)),f1=max(2*n/(len(r)+len(selected)) for n,r in zip(overlaps,refs)),multi=int(all(len(r)>1 for r in refs)))

def main():
    p=argparse.ArgumentParser()
    for n in ('source','first','repeat','output'):p.add_argument(n,type=pathlib.Path)
    a=p.parse_args();start=time.perf_counter();pin=json.loads((ROOT/'runs/X199-heldout-001/source-manifest.json').read_text())
    for f,h in pin['hashes'].items():assert sha((a.source/f).read_bytes())==h
    raw=gzip.decompress((a.first/'receipts.json.gz').read_bytes());again=gzip.decompress((a.repeat/'receipts.json.gz').read_bytes());assert raw==again
    timing=[json.loads((x/'timing.json').read_text()) for x in (a.first,a.repeat)];assert all(v['receipt_sha256']==sha(raw) for v in timing)
    rows=json.loads(raw);papers=json.loads((a.source/'qasper-test-v0.3.json').read_text())
    assert len(rows)==1451 and len(papers)==416
    lookup={(r['paper'],r['question']):r for r in rows};assert len(lookup)==len(rows)
    census=collections.Counter();metrics=collections.defaultdict(collections.Counter);pairs=collections.defaultdict(collections.Counter);eval_count=collections.Counter();controls=0;nunits=0;nsecs=0;checks=0
    for pid,paper in papers.items():
        units,sec,cost,mapping=candidates(paper);nunits+=len(units);nsecs+=len(sec)
        for q in paper['qas']:
            qid=q['question_id'];r=lookup[pid,qid];exp=expected(q['question'],units,sec,cost);validate(r,pid,qid,exp)
            if not controls and len(r['policies']['flat']['ranks'])>=2 and r['policies']['flat']['budgets']['4096']['ids']:
                for case in range(6):
                    b=copy.deepcopy(r);f=b['policies']['flat'];first=f['ranks'][0]
                    if case==0:b['question']='CORRUPT'
                    if case==1:first['id']=[-1,-1]
                    if case==2:first['score']+=1.
                    if case==3:first['bytes']+=1
                    if case==4:f['ranks'][0],f['ranks'][1]=f['ranks'][1],f['ranks'][0]
                    if case==5:f['budgets']['4096']['ids'].pop()
                    try:validate(b,pid,qid,exp)
                    except AssertionError:controls+=1
                    else:raise AssertionError('corruption accepted')
            refs=references(q,mapping,census);census['questions']+=1;census['eligible_questions']+=bool(refs);census['multi_only_questions']+=bool(refs) and all(len(v)>1 for v in refs)
            census['all_unanswerable_questions']+=bool(q['answers']) and all(v['answer']['unanswerable'] for v in q['answers'])
            out={}
            for policy,rs in r['policies'].items():
                eval_count[policy]+=rs['evaluated_paragraphs']+rs['evaluated_sections']
                for b in BUDGETS:
                    z=rs['budgets'][str(b)];ids=[tuple(i) for i in z['ids']];assert len(ids)==len(set(ids));assert z['bytes']==sum(cost[i] for i in ids)<=b
                    selected={norm(units[i][1]) for i in ids};o=outcome(selected,refs);out[policy,b]=o
                    m=metrics[policy,b];m.update(questions=1,bytes=z['bytes'],units=len(ids),eligible=int(bool(refs)))
                    if o is not None:
                        possible=any(sum(min(cost[i] for i in mapping[t]) for t in r0)<=b for r0 in refs)
                        assert not o['complete'] or possible
                        m.update(complete=o['complete'],all_complete=o['all_complete'],f1=o['f1'],oracle=int(possible),multi=o['multi'],multi_complete=o['multi']*o['complete'])
                    checks+=1
            if refs:
                for policy in TYPES[1:]:
                    for b in BUDGETS:
                        aa=out[policy,b]['complete'];base=out['flat',b]['complete']
                        pairs[policy,b].update(win=int(aa>base),loss=int(aa<base),tie=int(aa==base))
        assert time.perf_counter()-start<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
    assert controls==6 and all(v['paragraphs']==nunits and v['sections']==nsecs for v in timing)
    result={}
    for policy in TYPES:
        result[policy]={'evaluations':eval_count[policy],'budgets':{}}
        for b in BUDGETS:
            v=metrics[policy,b];n=v['eligible'];result[policy]['budgets'][str(b)]={**v,'complete_rate':v['complete']/n,'mean_f1':v['f1']/n,'multi_complete_rate':v['multi_complete']/v['multi'] if v['multi'] else None,'paired_vs_flat':dict(pairs[policy,b])}
    h=result['hard']['budgets']['4096'];f=result['flat']['budgets']['4096'];gates=dict(noninferiority=h['complete_rate']>=f['complete_rate']-.02,score_evaluations=eval_count['hard']<=.6*eval_count['flat'],bytes=h['bytes']<=1.1*f['bytes'],audit=True)
    final=dict(metrics=result,census=dict(census),gates=gates,gate_pass=all(gates.values()),audit_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,checked_policy_budgets=checks,corruptions_rejected=controls,repeat_exact=True,receipt_sha256=sha(raw));a.output.write_text(json.dumps(final,indent=2,sort_keys=True)+'\n');print(json.dumps(final,indent=2),flush=True)
if __name__=='__main__':main()
