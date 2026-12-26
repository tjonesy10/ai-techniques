"""Independent query, publication, process-exit and queue ownership audit."""
import collections,copy,json,lzma,pathlib
from x164_audit import resolve,agrees
from x163_audit import hashobj
RUN=pathlib.Path(__file__).resolve().parents[1]/'runs/X168-dev-001'
SOURCE=RUN.parent/'X163-dev-001'
def read(p):return json.loads(p.read_text())
def load(p):return json.loads(lzma.decompress(p.read_bytes()))
def validate(data,base,final,questions,plan):
    old={i:resolve(q,base,base) for i,q in questions.items()}
    new={i:resolve(q,base,final) for i,q in questions.items()}
    expected_stale={i for i in questions if old[i][1]!=new[i][1]}
    expected_ready={i for i,(q,d) in new.items() if q['status']=='READY'}
    assert len(data['tasks'])==len(questions) and {r['id'] for r in data['tasks']}==set(questions)
    semantic={};status=collections.Counter()
    for row in data['tasks']:
        i=row['id'];expect,dep=new[i];p=row['prepared'];result=row['result']
        assert row['stage']=='complete' and row['owner'] is None
        assert p['goal']==i and p['version']==1 and p['dependency']==dep and agrees({'output':p['output']},final,expect)
        assert p['id']==hashobj(['prepared-v1',i,1,dep,p['output']])
        if i in expected_ready:
            key=hashobj(['publication-v1',i,1,dep])
            assert result['status'] in ('PUBLISHED','ALREADY_PUBLISHED') and result['publication']==key and result['output']==p['output']
            assert row['view']==[dict(id=key,output=p['output'])]
        else:assert result==dict(status='HOLD_'+expect['status'],publication=None,output=None) and row['view']==[]
        semantic[i]=dict(prepared=p,view=row['view']);status[p['output']['status']]+=1
    pubs=data['publications'];assert len(pubs)==len(expected_ready) and {p['goal'] for p in pubs}==expected_ready
    for p in pubs:
        i=p['goal'];expect,dep=new[i]
        assert p['version']==1 and p['dependency']==dep and p['id']==hashobj(['publication-v1',i,1,dep]) and agrees(p,final,expect)
    assert data['faults']==dict(proposer=1,reviewer=1)
    crashes=data['crashes'];assert len(crashes)==2 and {c['role'] for c in crashes}=={'proposer','reviewer'}
    owners={c['owner']:c['role'] for c in crashes}
    for c in crashes:assert c['recovered']==1 and c['exitcode']==(81 if c['role']=='proposer' else 82)
    stage={i:('pending',None) for i in questions};claims=collections.Counter();recovered={};stale=set();seq=0;prepared=0;complete=0
    active={}
    for ev in data['events']:
        i=ev['id'];o,n,w,reason=ev['oldstage'],ev['newstage'],ev['owner'],ev['reason']
        assert ev['seq']==seq+1;seq+=1
        assert stage[i][0]==o
        if reason=='claim':
            assert stage[i][1] is None and w not in active
            assert (o,n)==('pending','proposing') and w.startswith('proposer-') or (o,n)==('prepared','reviewing') and w.startswith('reviewer-')
            stage[i]=(n,w);active[w]=i;claims[n]+=1
            continue
        assert stage[i][1]==w and active.get(w)==i;del active[w]
        if reason=='owner_exit_recovery':
            role=owners[w];assert w not in recovered
            assert (o,n)==('proposing','pending') if role=='proposer' else (o,n)==('reviewing','prepared')
            assert i==plan['faults'][role];recovered[w]=i
        elif reason=='prepared':assert (o,n)==('proposing','prepared');prepared+=1
        elif reason=='STALE_SOURCE':
            assert (o,n)==('reviewing','pending') and i in expected_stale and i not in stale;stale.add(i)
        else:
            assert (o,n)==('reviewing','complete')
            result=next(r['result'] for r in data['tasks'] if r['id']==i)
            assert reason==result['status'];complete+=1
        stage[i]=(n,None)
    assert not active and all(x==('complete',None) for x in stage.values())
    assert set(recovered)==set(owners) and stale==expected_stale
    assert claims['proposing']==len(questions)+len(stale)+1 and claims['reviewing']==len(questions)+len(stale)+1
    assert prepared==len(questions)+len(stale) and complete==len(questions)
    return dict(tasks=len(questions),correct=len(questions),ready=len(expected_ready),held=len(questions)-len(expected_ready),stale_requeued=len(stale),publications=len(pubs),claims=dict(claims),crashes=len(crashes),events=seq,status=status),semantic
def main():
    base={p['id']:p for p in map(json.loads,(SOURCE/'source.jsonl').read_text().splitlines())}
    questions={q['id']:q for q in read(SOURCE/'plan.json')};plan=read(RUN/'plan.json')
    mutations=read(RUN.parent/'X164-dev-001/mutations.json')
    final=copy.deepcopy(base)
    for e in mutations[1]+mutations[2]:
        if e['action']=='cost':final[e['id']]['cost_value']=final[e['id']]['cost_value']*1.25+.001
        elif e['action']=='add':final[e['row']['id']]=e['row']
    assert {p['id']:p for p in plan['upserts']}=={i:p for i,p in final.items() if base.get(i)!=p}
    results={};semantics={};raw={}
    for variant in ('w1','w4','w1-repeat','w4-repeat'):
        d=load(RUN/(variant+'.json.xz'));raw[variant]=d;results[variant],semantics[variant]=validate(d,base,final,questions,plan)
    repeat=all(x==semantics['w1'] for x in semantics.values())
    ref=raw['w4'];bad=[]
    d=copy.deepcopy(ref);d['events'][0]['oldstage']='complete';bad.append(d)
    d=copy.deepcopy(ref);d['events'][1]['seq']=999;bad.append(d)
    d=copy.deepcopy(ref);d['publications'].append(copy.deepcopy(d['publications'][0]));bad.append(d)
    d=copy.deepcopy(ref);d['crashes'][0]['recovered']=0;bad.append(d)
    d=copy.deepcopy(ref);next(t for t in d['tasks'] if t['view'])['prepared']['output']['receipt']['computed']=99999;bad.append(d)
    d=copy.deepcopy(ref);next(e for e in d['events'] if e['reason']=='STALE_SOURCE')['reason']='PUBLISHED';bad.append(d)
    rejected=0
    for d in bad:
        try:validate(d,base,final,questions,plan)
        except (AssertionError,KeyError,TypeError,ValueError,IndexError):rejected+=1
    gates=dict(all_144_exact=True,zero_duplicate_or_stale_publication=True,two_crashes_each=True,no_stranded_claims=True,semantic_repeat=repeat,corruptions=rejected==6)
    result=dict(results=results,gates=gates,passed=all(gates.values()),corruptions_rejected=rejected,order_variation=raw['w4']['events']!=raw['w4-repeat']['events'])
    (RUN/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));assert result['passed']
if __name__=='__main__':main()
