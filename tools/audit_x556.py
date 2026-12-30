"""Independent source and score recount; does not import candidate runner."""
import argparse, hashlib, json, re, unicodedata
from pathlib import Path

def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def normalize(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def adjudicate(pair, scores):
    order=sorted(range(7),key=lambda j:(-scores[j],j))
    return pair==order[:2]
def audit(root,one,two):
    doc=(Path(__file__).resolve().parents[1]/'docs/compact-intent-qualification-protocol.md').read_text()
    pins=re.findall(r'^- `([^`]+)`: `([0-9a-f]{40})`$',doc,re.M)
    mapping={};ambiguity={}
    for path,h in pins:
        b=(root/path).read_bytes()
        assert hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==h
        if path=='LICENSE':continue
        category=path.split('/')[1];split=Path(path).name.split('_')[0]
        for i,x in enumerate(json.loads(b)[category]):
            s=''.join(seg['text'] for seg in x['data']);k=normalize(s)
            mapping.setdefault((split,category,k),(i,s))
            ambiguity.setdefault(k,set()).add((split,category))
    classes=sorted({k[1] for k in mapping})
    expected=[]
    for split,n in [('train',20),('validate',40)]:
        for category in classes:
            texts=[k[2] for k in mapping if k[:2]==(split,category) and len(ambiguity[k[2]])==1]
            for k in sorted(texts,key=lambda s:digest('X556|'+split+'|'+s))[:n]:
                i,s=mapping[split,category,k];expected.append((split,category,i,s,digest(k)))
    A=json.loads(one.read_bytes());B=json.loads(two.read_bytes())
    assert len(expected)==420
    assert len({x[-1] for x in expected})==420
    for ar in (A,B):
        assert [tuple(r[k] for k in ['split','label','index','text','id']) for r in ar['rows']]==expected
    # Recompute class offset choices using direct comparisons rather than
    # calling rank or candidate implementation.
    for ar in (A,B):
        for r in ar['rows']:
            assert len(r['logits'])==7 and all(len(v)==3 for v in r['logits'])
            assert r['scores']==[x[1]-(x[0] if x[0]>x[2] else x[2]) for x in r['logits']]
        adj=[0]*7
        for _ in range(2):
            for j in range(7):
                attempts=[]
                for v in range(-3,4):
                    a=adj.copy();a[j]=v
                    successes=0
                    for r in ar['rows'][:140]:
                        best=max(range(7),key=lambda k:(r['scores'][k]+a[k],-k))
                        successes+=classes[best]==r['label']
                    attempts.append((successes,-abs(v),-v,v))
                adj[j]=max(attempts)[3]
        assert ar['bias']==adj
    result={};mutants=0;delta=0.
    for a,b in zip(A['rows'],B['rows']):
        for v,w in zip(a['logits'],b['logits']):
            delta=max(delta,max(abs(x-y) for x,y in zip(v,w)))
    assert delta<=1e-5
    for arm in ['native','calibrated','lexical']:
        correct=top2=wins=ties=0;per={c:[0,0] for c in classes}
        for a,b in zip(A['rows'][140:],B['rows'][140:]):
            assert a[arm]==b[arm]
            for ar,r in [(A,a),(B,b)]:
                s=r['scores'] if arm=='native' else [x+y for x,y in zip(r['scores'],ar['bias'])] if arm=='calibrated' else r['lex_scores']
                assert adjudicate(r[arm],s)
                # Every wrong first choice must fail the receipt's score consistency.
                for wrong in range(7):
                    if wrong!=r[arm][0]:
                        assert not adjudicate([wrong,r[arm][1]],s);mutants+=1
                # Reverse serialization, restore candidate identity, same ranking.
                rev=dict(reversed(list(enumerate(s))))
                assert sorted(rev,key=lambda i:(-rev[i],i))[:2]==r[arm]
            s=a['scores'] if arm=='native' else [x+y for x,y in zip(a['scores'],A['bias'])] if arm=='calibrated' else a['lex_scores']
            g=classes.index(a['label']);correct+=a[arm][0]==g;top2+=g in a[arm];per[a['label']][0]+=a[arm][0]==g;per[a['label']][1]+=1
            wins+=sum(s[g]>s[j] for j in range(7) if j!=g);ties+=sum(s[g]==s[j] for j in range(7) if j!=g)
        result[arm]={'correct':correct,'top2':top2,'per_class':per,'pairwise_auc':(wins+ties/2)/(280*6)}
    return dict(scores=result,mutants=mutants,max_logit_delta=delta,bias=A['bias'],timing=[A['timing'],B['timing']])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','one','two'):p.add_argument(k,type=Path)
    a=p.parse_args();print(json.dumps(audit(a.root,a.one,a.two),indent=2))
