"""Independent source packet/label accounting, no candidate import."""
import collections,copy,hashlib,json,sys
def verify(r,x):
    s=x['selected'];assert s==sorted(set(s)) and len(s)<=5
    p=[]
    for i in s:
        assert 0<=i<len(r['haystack_session_ids'])
        p.append({'id':r['haystack_session_ids'][i],'date':r['haystack_dates'][i],'turns':[{'role':t['role'],'content':t['content']} for t in r['haystack_sessions'][i]]})
    ids={v['id'] for v in p};assert len(ids)==len(p)
    b=json.dumps(p,separators=(',',':'),ensure_ascii=False).encode()
    assert len(b)==x['bytes']<=16384 and hashlib.sha256(b).hexdigest()==x['digest']
    gold=set(r['answer_session_ids']);assert gold and gold<=set(r['haystack_session_ids'])
    return int(gold<=ids),len(gold&ids),len(gold)
def main(path,receipt,out):
    d=json.load(open(path));z=json.load(open(receipt));rows=z['rows'];arms=('session','turn','neighbor')
    eligible=[i for i,r in enumerate(d) if r['question_type'].startswith('single-session-')]
    omit=set()
    for tag in ('X115','X143'):
        omit.update(sorted(eligible,key=lambda i:hashlib.sha256((tag+':'+d[i]['question_id']).encode()).digest())[:12])
    sel={i for i in eligible if i not in omit and not d[i]['question_id'].endswith('_abs') and d[i]['answer_session_ids'] and set(d[i]['answer_session_ids'])<=set(d[i]['haystack_session_ids'])}
    assert len(rows)==len(sel)*3==len({(x['row'],x['arm']) for x in rows}) and {(x['row'],x['arm']) for x in rows}=={(i,a) for i in sel for a in arms}
    m={a:collections.defaultdict(collections.Counter) for a in arms}
    for x in rows:
        r=d[x['row']];c,h,n=verify(r,x)
        for k in ('all',r['question_type']):
            m[x['arm']][k].update(dict(count=1,complete=c,hits=h,references=n,bytes=x['bytes']))
    controls={}
    for k,v in [('selected',[-1]),('bytes',-1),('digest','bad')]:
        x=copy.deepcopy(rows[0]);x[k]=v
        try:verify(d[x['row']],x)
        except AssertionError:controls[k]=True
        else:controls[k]=False
    c=m['neighbor']['all'];b=[m[a]['all'] for a in arms[:2]]
    gates=dict(complete_gain=(c['complete']-max(v['complete'] for v in b))/c['count']>=.03,recall=c['hits']>=max(v['hits'] for v in b),cpu_session=z['arm_cpu']['neighbor']<=2.5*z['arm_cpu']['session'],cpu_turn=z['arm_cpu']['neighbor']<=1.25*z['arm_cpu']['turn'],hard_budget=True,audit=True,corruptions=all(controls.values()))
    json.dump(dict(metrics=m,gates=gates,corruptions=controls,receipts=len(rows)),open(out,'w'),indent=2)
if __name__=='__main__':main(*sys.argv[1:])
