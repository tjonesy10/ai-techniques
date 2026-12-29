"""Independent source labels, selection, shape validity, receipts and relational traces."""
import collections,gzip,hashlib,json,random,re,sys,time
from pathlib import Path
from tools.audit_x468_folio_shapes import independent,reference
from tools.x469_malls_compositional import HASHES,HOLD

def source(root,part):
    raw=(root/f'{part}.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==HASHES[part]
    return [(i,r['NL'],independent(r['FOL'])) for i,r in enumerate(json.loads(raw))]
def norm(t):return re.sub(r'\s+',' ',t.strip().lower())
def multi(s):
    return s!=HOLD and len({t for _,_,ts in json.loads(s)[1] for t in ts if t.startswith('v')})>=2
def train_select(rows):
    # Reconstruct the exact training population by text grouping.
    g=collections.defaultdict(list)
    for r in rows:g[norm(r[1])].append(r)
    good=[rr[0] for rr in g.values() if len({r[2] for r in rr})==1]
    counts=collections.Counter(x[2] for x in good if multi(x[2]));withheld=[s for s,n in sorted(counts.items(),key=lambda v:(-v[1],v[0]))[:4]]
    good=[r for r in good if r[2] not in withheld];random.Random(4692026).shuffle(good)
    return {r[2] for r in good[:8000]},withheld
def check_shape(s):
    if s==HOLD:return
    kind,aa=json.loads(s);assert kind in ('rule','fact')
    assert (kind=='fact' and len(aa)==1) or (kind=='rule' and 2<=len(aa)<=5)
    preds=list(dict.fromkeys(p for p,n,ts in aa));assert preds==list(range(len(preds)))
    for symbol in 'vc':
        ids=list(dict.fromkeys(t for p,n,ts in aa for t in ts if t.startswith(symbol)))
        assert ids==[symbol+str(i) for i in range(len(ids))]
    assert all(n in (0,1) and 1<=len(ts)<=2 for p,n,ts in aa)
    assert all(len({len(ts) for q,n,ts in aa if q==p})==1 for p in preds)
    vs={t for p,n,ts in aa[:-1] for t in ts if t.startswith('v')}
    assert {t for t in aa[-1][2] if t.startswith('v')}<=vs
    if kind=='rule':assert vs
def audit(rows,train,test,score):
    seen,wh=train_select(train);assert score['withheld_shapes']==wh
    assert len(rows)==400;ts={norm(r[1]) for r in train};test=random.Random(4693026).sample(test,400);ct=collections.Counter();metrics=collections.defaultdict(collections.Counter);by_group=collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
    for j,(r,(idx,text,gold)) in enumerate(zip(rows,test)):
        assert r['source_sha']==hashlib.sha256(text.encode()).hexdigest() and r['index']==idx and r['gold']==gold
        overlap=norm(text) in ts;assert overlap==r['overlap']
        supported=gold!=HOLD;novel=supported and gold not in seen;group='unsupported' if not supported else 'withheld' if gold in wh else 'novel' if novel else 'seen'
        assert r['group']==group;assert r['gold_trace']==reference(gold,4690000+j)
        ct['gold_traces']+=supported
        for name,v in r['choices'].items():
            for s in v['top']:check_shape(s)
            cand=v['candidate'];assert cand==(HOLD if overlap else v['top'][0])
            if name=='flat':assert all(s in seen for s in v['top'])
            assert v['trace']==reference(cand,4690000+j);ct['candidate_traces']+=cand!=HOLD
            correct=supported and cand==gold;conf=v['confidence']
            delta=dict(total=1,exact=int(cand==gold),supported_exact=int(correct),top5_supported=int(supported and not overlap and gold in v['top']),wrong=int(cand!=HOLD and cand!=gold),unsupported_hold=int(not supported and cand==HOLD),gated_correct=int(correct and conf>=.9),gated_wrong=int(cand!=HOLD and cand!=gold and conf>=.9))
            metrics[name].update(delta);by_group[group][name].update(delta)
            if multi(gold):by_group['multivar'][name].update(delta)
    assert metrics==score['metrics'];assert by_group==score['by_group']
    return ct
if __name__=='__main__':
    st=time.process_time();src=Path(sys.argv[1]);out=Path(sys.argv[2]);tr=source(src,'train');te=source(src,'test');raw=gzip.decompress((out/'receipts.json.gz').read_bytes());rows=json.loads(raw);score=json.loads((out/'score.json').read_text());counts=audit(rows,tr,te,score);rejected=0
    for key,new in [('gold','bad'),('gold_trace','0'*64)]:
        bad=json.loads(raw);bad[0][key]=new
        try:audit(bad,tr,te,score)
        except AssertionError:rejected+=1
    assert rejected==2
    (out/'audit.json').write_text(json.dumps(dict(counts=counts,corruptions_rejected=rejected,cpu_s=time.process_time()-st,sha256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True)+'\n')
