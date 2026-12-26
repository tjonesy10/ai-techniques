"""Independent candidate feature, coefficient, ranking and coverage verification."""
import argparse,collections,copy,hashlib,itertools,json,math
from pathlib import Path
from tools.x249_branch_audit import words,reconstruct,anchor
POL=('history','polarity','learned')
def feature_inputs(x,parts,reply):
    q=words(x['target_turn']['question'])
    h=words(' '.join(z['question']+' '+z['answer'] for z in x['history_turns']))
    c=words(x['clarification_turn']['question']);r=words(reply)
    yes=r[:1] in (['yes'],['yeah'],['yep']);no=r[:1] in (['no'],['nope']);f=c if yes else r
    queries=[q,h,c,r,f,q+h+c+r,q+h,q+h+f+f]
    n=len(parts);avg=sum(len(b) for b in parts)/n if n else 1.
    views=[];coverage=[]
    for query in queries:
        qc=collections.Counter(query);v=[];cv=[]
        for b in parts:
            sc=0.;matches=0
            for token,m in qc.items():
                tf=b.count(token)
                if tf:
                    matches+=1;df=sum(token in other for other in parts)
                    sc+=m*math.log(1+(n-df+.5)/(df+.5))*tf*2.2/(tf+1.2*(.25+.75*len(b)/avg))
            v.append(sc);cv.append(matches/len(qc) if qc else 0.)
        views.append(v);coverage.append(cv)
    feats=[]
    for i,b in enumerate(parts):
        out=[]
        for v,cv in zip(views,coverage):
            mx=max(v,default=0.);out.extend((v[i]/mx if mx else 0.,cv[i]))
        contiguous=bool(f) and (' '+' '.join(f)+' ' in ' '+' '.join(b)+' ')
        out.extend((i/max(1,n-1),math.log1p(len(b)),float(contiguous),float(yes),float(no)))
        feats.append(out)
    return feats,views[-2],views[-1]
def train_census(train,val):
    blocked={hashlib.sha256(x['story'].encode()).hexdigest() for x in val};c=collections.Counter()
    for x in train:
        if x['ambiguity']!='ambiguous':continue
        if hashlib.sha256(x['story'].encode()).hexdigest() in blocked:c['overlap_train_turns_removed']+=1;continue
        c['ambiguous_turns']+=1;parts=reconstruct(x['story'])
        for b in x['clarification_turn']['answers']:
            a=anchor(parts,b['org_ans']);c['branches']+=1
            if a:c['anchored_branches']+=1;c['candidate_blocks']+=len(parts);c['positive_blocks']+=len(a)
    return dict(c)
def audit(val,rows,art):
    ids=[i for i,x in enumerate(val) if x['ambiguity']=='ambiguous']
    if ids!=[x['row'] for x in rows]:raise ValueError('row census')
    if any(len(art[k])!=21 for k in ('mean','scale','coef')) or not all(x>0 for x in art['scale']):raise ValueError('model shape')
    decisions=0;score_checks=0;cc=collections.Counter();pp={p:collections.Counter() for p in POL}
    for r in rows:
        x=val[r['row']];parts=reconstruct(x['story']);ans=x['clarification_turn']['answers']
        if r['block_lengths']!=list(map(len,parts)) or [b['branch'] for b in r['branches']]!=list(range(len(ans))):raise ValueError('block/branch census')
        cc['turns']+=1;cc['branches']+=len(ans)
        for b,a in zip(r['branches'],ans):
            feats,h,f=feature_inputs(x,parts,a['clr_ans'])
            learned=[sum((v-m)/s*w for v,m,s,w in zip(values,art['mean'],art['scale'],art['coef']))+art['intercept'] for values in feats]
            actual=anchor(parts,a['org_ans']);g=set(actual)
            if b['gold']!=actual:raise ValueError('anchor')
            cc['eligible']+=bool(g)
            for p,vals in zip(POL,(h,f,learned)):
                if len(vals)!=len(b['scores'][p]) or any(abs(v-z)>1.1e-10 for v,z in zip(vals,b['scores'][p])):raise ValueError('score')
                ordered=sorted(enumerate(vals),key=lambda q:(-round(q[1],10),q[0]))
                t=[i for i,_ in ordered[:3]]
                if t!=b['top'][p]:raise ValueError('rank')
                score_checks+=len(vals);decisions+=1
                pp[p]['selected_words3']+=sum(len(parts[j]) for j in t);pp[p]['hit1']+=bool(t[:1] and t[0] in g);pp[p]['hit3']+=bool(g&set(t))
        for a,b in itertools.combinations(r['branches'],2):
            ga,gb=set(a['gold']),set(b['gold'])
            if not ga or not gb or ga&gb:continue
            cc['disjoint_pairs']+=1
            for p in POL:
                at,bt=a['top'][p],b['top'][p]
                pp[p]['pair1']+=bool(at[:1] and bt[:1] and at[0] in ga and bt[0] in gb)
                pp[p]['pair3']+=bool(set(at)&ga and set(bt)&gb)
                pp[p]['contaminated_pair3']+=bool(set(at)&gb or set(bt)&ga)
    return {'census':dict(cc),'policies':{k:dict(v) for k,v in pp.items()},'decisions':decisions,'score_checks':score_checks}
def run(train,val,out):
    tr=json.loads(train.read_bytes())['data'];va=json.loads(val.read_bytes())['data'];art=json.loads((out/'model.json').read_text());rows=json.loads((out/'receipts.json').read_text())
    if train_census(tr,va)!=art['train_census']:raise ValueError('training census')
    summary=audit(va,rows,art);controls=[lambda r:r.pop(),lambda r:r[0]['branches'].pop(),lambda r:r[0]['branches'][0].__setitem__('gold',[-1]),lambda r:r[0]['branches'][0]['top'].__setitem__('history',[-1]),lambda r:r[0]['branches'][0]['scores']['learned'].__setitem__(0,-100.),lambda r:r[0]['block_lengths'].__setitem__(0,-1)]
    rejected=0
    for alter in controls:
        bad=copy.deepcopy(rows);alter(bad)
        try:audit(va,bad,art)
        except ValueError:rejected+=1
        else:raise ValueError('corruption accepted')
    return summary|{'controls_rejected':rejected,'train_census':art['train_census']}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('train',type=Path);p.add_argument('val',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(run(a.train,a.val,a.out),indent=2,sort_keys=True))
