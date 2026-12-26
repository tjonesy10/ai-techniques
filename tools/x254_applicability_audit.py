"""Independent earlier source pipeline and TF-IDF score checks."""
import argparse,collections,json,re
from pathlib import Path
from tools.x253_cell_audit import reconstruct,columns,words,yset
from tools.x251_finclarify_audit import canon,digest,bucket,score
def feature_rows(data):
    outcomes={r['id']:r for r in reconstruct(data)}
    for doc in data:
        table=doc['table']['table'];head,cols=columns(table);group=digest(canon([table,[p['text'] for p in sorted(doc['paragraphs'],key=lambda p:p['order'])]]))
        ts=sorted(doc['questions'],key=lambda t:t['order'])
        for i,t in enumerate(ts):
            e=outcomes[t['uid']];p=e['pred']['strict']
            if not p:continue
            q=t['question'] if not e['temporal'] else ts[i-1]['question']+' '+t['question'];r,c=p['row'],p['col'];label=str(table[r][0]);hdr=str(table[head][c]);w=words(q);l=words(label)
            n=[int(e['temporal']),len(w),len(l),len(yset(q)),len(table),r,c,head,len(table[r]),len(re.findall('[0-9]',str(table[r][c]))),len(cols),len(l)/max(1,len(w))]
            g=e['gold'];stat='unknown' if g is None else 'correct' if p['value']==g['value'] and p['year'] in g['years'] else 'wrong'
            yield dict(id=t['uid'],g=group,q=q,h=label+' '+hdr,n=n,y=int(stat=='correct'),status=stat,head=int(bool(re.match(r'(?i)^(?:what (?:is|was|are|were|amount)|how much (?:is|was|are|were))\b',q.strip()))))
def threshold(rows,m):
    pairs=[(score(r,m),r['y']) for r in rows]; choices=[]
    for j in range(50,100):
        t=j/100; accepted=[y for p,y in pairs if p>=t]
        if len(accepted)>=10 and sum(accepted)/len(accepted)>=.9:choices.append((len(accepted),t))
    return max(choices)[1] if choices else None
def check(r,m,rr):
    assert (rr['g'],rr['status'])==(r['g'],r['status'])
    assert set(rr['score'])==set(m)
    ex={'strict_all':1,'hold_all':0,'head':r['head']}
    for k,v in m.items():
        p=score(r,v);assert abs(p-rr['score'][k])<1e-10
        ex[k]=int(p>=.5);t=v['threshold'];ex[k+'_cal']=int(t is not None and p>=t)
    assert rr['pred']==ex
    return ex
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('train');p.add_argument('val');p.add_argument('out');a=p.parse_args();train,val=[json.loads(Path(f).read_text()) for f in (a.train,a.val)]
    out=Path(a.out);models=json.loads((out/'models.json').read_text());rec=json.loads((out/'receipts.json').read_text());vr=list(feature_rows(val));tr=list(feature_rows(train));banned={digest(canon([d['table']['table'],[p['text'] for p in sorted(d['paragraphs'],key=lambda p:p['order'])]])) for d in val};ca=[r for r in tr if r['g'] not in banned and bucket(r['g'])==0]
    assert {r['id'] for r in vr}==set(rec)
    for k,m in models.items():assert threshold(ca,m)==m['threshold']
    tally=collections.defaultdict(collections.Counter)
    for r in vr:
        for k,d in check(r,models,rec[r['id']]).items():tally[k][('released_' if d else 'held_')+r['status']]+=1
    from copy import deepcopy
    r=vr[0];rr=rec[r['id']];controls=0
    for field,sub,value in [('g',None,'bad'),('status',None,'bad'),('score','question',-1),('pred','head',1-rr['pred']['head']),('pred','rich_cal',1-rr['pred']['rich_cal']),('pred','strict_all',0)]:
        m=deepcopy(rr)
        if sub is None:m[field]=value
        else:m[field][sub]=value
        try:check(r,models,m)
        except AssertionError:controls+=1
    assert controls==6
    print(json.dumps(dict(rows=len(vr),scores=2*len(vr),calibration_scores=2*len(ca),decisions=7*len(vr),controls_rejected=controls,tally=tally),sort_keys=True))
