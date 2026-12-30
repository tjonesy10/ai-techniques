"""Conditional mention scoring; publisher spans are supplied, not detected."""
import csv
import datetime as dt
import hashlib
import json
import math
import re
import resource
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LogisticRegression

PINS = {
    'development': 'b9a01434fcf58d8c2f9bc762480c27e58ce466cf1ffe8b09cfecbc7a20d2d634',
    'test': '1c35e36d5b14f6313ec3f6cd67b275de282595dd59e59390e00cfff9897a6819',
}
TOK = re.compile(r"\w+|[^\w\s]", re.UNICODE)
ARMS = ('nearest', 'preceding', 'geometry', 'lexical')


def sha(x):
    return hashlib.sha256(x if isinstance(x, bytes) else x.encode()).hexdigest()


def norm(text):
    return ' '.join(text.casefold().split())


def valid_span(text, pos, mention):
    # Independent byte scan, not slicing by code point twice.
    if not (0 <= pos <= len(text) and mention and
            text[pos:pos+len(mention)] == mention):
        return False
    raw = text.encode()
    start = 0
    for _ in range(pos):
        n = raw[start]
        start += 1 if n < 128 else 2 if n < 224 else 3 if n < 240 else 4
    return raw[start:start+len(mention.encode())].decode() == mention


def read(path):
    rows, excluded = [], Counter()
    with path.open(encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            text = r['Text']
            p = int(r['Pronoun-offset'])
            cs = tuple((int(r[k+'-offset']), r[k]) for k in ('A', 'B'))
            if len({p, *(pos for pos, _ in cs)}) != 3 or not all(
                valid_span(text, pos, m) for pos, m in ((p,r['Pronoun']), *cs)
            ):
                excluded['offset'] += 1
                continue
            assert all(r[k+'-coref'] in ('TRUE','FALSE') for k in ('A','B'))
            rows.append(dict(id=r['ID'], text=text, p=p, pron=r['Pronoun'],
                candidates=cs, gold={pos for (pos,_),k in zip(cs,('A','B'))
                    if r[k+'-coref']=='TRUE'}, url=r['URL']))
    return rows, excluded


def features(r, c, lexical):
    pos, name = c
    text, p, pron = r['text'], r['p'], r['pron']
    other = next(o for o in r['candidates'] if o != c)
    d = pos - p
    inter = text[min(pos,p):max(pos,p)]
    f = {
        'logdist': math.log1p(abs(d)),
        'before': float(d < 0),
        'punct': min(10, sum(ch in '.!?' for ch in inter)),
        'name_count': math.log1p(len(re.findall(re.escape(name),text,re.I))),
        'name_chars': math.log1p(len(name)),
        'closer': float(abs(d) < abs(other[0]-p)),
        'relative': math.log1p(abs(d))-math.log1p(abs(other[0]-p)),
    }
    if not lexical:
        return f
    pat = re.compile('|'.join(re.escape(m) for m in sorted(
        {pron, *(n for _,n in r['candidates'])}, key=lambda m:(-len(m),m))),
        re.I)

    def tokens(s):
        return TOK.findall(pat.sub(' MENTION ',s).casefold())

    for prefix, left, right in (('c',pos,pos+len(name)),
                                 ('p',p,p+len(pron))):
        a, b = tokens(text[:left])[-5:], tokens(text[right:])[:5]
        for j, t in enumerate(reversed(a),1):
            f[f'{prefix}:L{j}:{t}'] = 1.
        for j, t in enumerate(b,1):
            f[f'{prefix}:R{j}:{t}'] = 1.
    lo, hi = sorted(((pos,len(name)),(p,len(pron))))
    ts = tokens(text[lo[0]+lo[1]:hi[0]])
    for side, vals in (('first',ts[:5]),('last',ts[-5:])):
        for j,t in enumerate(vals):
            f[f'i:{side}:{j}:{t}'] = 1.
    return f


def choose(cs, scores):
    return min(zip(cs,scores),key=lambda a:(-a[1],a[0][0]))[0][0]


def guarded(cs, scores):
    ok = [c[0] for c,s,o in zip(cs,scores,reversed(scores))
          if s >= .9 and o <= .1]
    return ok[0] if len(ok)==1 else None


def heuristic(r, arm):
    cs = r['candidates']
    p = r['p']
    before = [c for c in cs if c[0] < p]
    return min(before if arm=='preceding' and before else cs,
               key=lambda c:(abs(c[0]-p),c[0]))[0]


def independent_audit(poly, desired, guarded_pos, r, scores):
    # Direct membership / coordinate acceptance and proposal ranking.
    cand = r['candidates']
    assert desired in {c[0] for c in cand}
    if scores is not None:
        i = 0 if scores[0] > scores[1] else 1 if scores[1] > scores[0] else int(cand[1][0] < cand[0][0])
        assert desired == cand[i][0]
        expected = None
        if scores[i] >= .9 and scores[1-i] <= .1:
            expected = cand[i][0]
        assert guarded_pos == expected
    assert poly == (len(r['gold']) == 1 and desired in r['gold'])


def summarize(preds):
    c = Counter()
    strata = defaultdict(Counter)
    squared = 0.
    for r, chosen, g, scores in preds:
        truth = r['gold']
        good = truth == {chosen}
        group = ('M' if r['pron'].casefold() in ('he','him','his')
                 else 'F' if r['pron'].casefold() in ('she','her','hers') else 'other')
        for x in (c,strata[group]):
            x['rows'] += 1
            x['forced_correct' if good else 'forced_wrong'] += 1
            x['guard_hold' if g is None else 'guard_correct' if truth=={g}
              else 'guard_wrong'] += 1
            x['tp'] += int(chosen in truth)
            x['fp'] += int(chosen not in truth)
            x['fn'] += len(truth-{chosen})
        independent_audit(good,chosen,g,r,scores)
        if scores is not None:
            squared += sum((s-int(o in truth))**2 for (o,_),s in zip(r['candidates'],scores))
    for x in (c,*strata.values()):
        assert x['rows']==x['forced_correct']+x['forced_wrong']==x['guard_correct']+x['guard_wrong']+x['guard_hold']
        x['pair_f1'] = 2*x['tp']/max(1,2*x['tp']+x['fp']+x['fn'])
    return dict(counts=dict(c),strata={k:dict(v) for k,v in strata.items()},
                brier=squared/(2*len(preds)) if preds[0][3] is not None else None)


def matrix(rows, hasher, lexical):
    return hasher.transform(features(r,c,lexical) for r in rows for c in r['candidates'])


def replay(rows, models, hasher):
    t0, w0 = time.process_time(), time.monotonic()
    allpred, timings, audit = {}, {}, 0
    for arm in ARMS:
        start = time.process_time()
        if arm in ('nearest','preceding'):
            pred = [(r,heuristic(r,arm),None,None) for r in rows]
            timings[arm] = time.process_time()-start
        else:
            model = models[arm]
            x = matrix(rows,hasher,arm=='lexical')
            scores = model.predict_proba(x)[:,1].reshape(-1,2)
            pred = [(r,choose(r['candidates'],s),guarded(r['candidates'],s),s)
                    for r,s in zip(rows,scores)]
            timings[arm] = time.process_time()-start
            # Scalar dot product independent of sklearn predict_proba.
            for i in range(x.shape[0]):
                row=x.getrow(i)
                z=math.fsum(float(v)*float(model.coef_[0,j]) for j,v in zip(row.indices,row.data))+float(model.intercept_[0])
                assert abs((1/(1+math.exp(-z)))-scores.flat[i])<1e-10
                audit+=1
        allpred[arm]=pred
    results={k:summarize(v) for k,v in allpred.items()}
    records=[(arm,r['id'],chosen,g,None if scores is None else
              sorted((c[0],round(float(s),12)) for c,s in zip(r['candidates'],scores)))
             for arm,ps in allpred.items() for r,chosen,g,scores in ps]
    digest=sha(json.dumps(sorted(records)))
    return dict(results=results,cpu=timings,digest=digest,checked_scores=audit,
                wall=time.monotonic()-w0,total_cpu=time.process_time()-t0),allpred


def ci(p1,p0):
    by=defaultdict(lambda:[0,0])
    for (r, c, _, _),(r0,c0,_,_) in zip(p1,p0):
        assert r['id']==r0['id']
        v=by[r['url']]
        v[0]+=int(r['gold']=={c})-int(r['gold']=={c0});v[1]+=1
    arr=np.array(list(by.values()))
    rng=np.random.default_rng(549)
    vals=[]
    for _ in range(2000):
        v=arr[rng.integers(len(arr),size=len(arr))].sum(axis=0)
        vals.append(v[0]/v[1])
    return np.quantile(vals,[.025,.975]).tolist()


def run(root):
    started=dt.datetime.now(dt.timezone.utc).isoformat()
    start=time.process_time()
    for k,h in PINS.items():
        assert sha((root/f'gap-{k}.tsv').read_bytes())==h
    fit,ex_fit=read(root/'gap-development.tsv')
    test,ex_test=read(root/'gap-test.tsv')
    urls={r['url'] for r in fit}; texts={norm(r['text']) for r in fit}
    initial=len(test)
    test=[r for r in test if r['url'] not in urls and norm(r['text']) not in texts]
    ex_test['overlap']=initial-len(test)
    assert len({r['id'] for r in fit+test})==len(fit+test)
    hasher=FeatureHasher(n_features=4096,input_type='dict',alternate_sign=False)
    setup=time.process_time()-start
    fit_cpu={}; models={}
    y=[int(c[0] in r['gold']) for r in fit for c in r['candidates']]
    for arm in ('geometry','lexical'):
        t=time.process_time()
        x=matrix(fit,hasher,arm=='lexical')
        models[arm]=LogisticRegression(C=1,solver='liblinear',max_iter=500,random_state=549).fit(x,y)
        fit_cpu[arm]=time.process_time()-t
    forward,preds=replay(test,models,hasher)
    backward,_=replay([dict(r,candidates=tuple(reversed(r['candidates']))) for r in reversed(test)],models,hasher)
    ct={a:forward['results'][a]['counts'] for a in ARMS}
    best=max(ARMS[:-1],key=lambda a:ct[a]['forced_correct'])
    interval=ci(preds['lexical'],preds[best])
    gates=[True,True,not any(r['url'] in urls or norm(r['text']) in texts for r in test),
           len(test)>=1000,forward['checked_scores']==backward['checked_scores']==4*len(test),
           forward['digest']==backward['digest'] and max(forward['wall'],backward['wall'])<=120]
    lex,geo=ct['lexical'],ct['geometry']
    def cpu_gate(replay):
        return replay['cpu']['lexical']/max(1,lex['forced_correct']) <= 1.25*replay['cpu']['geometry']/max(1,geo['forced_correct'])
    adoption=[(lex['forced_correct']-ct[best]['forced_correct'])/len(test)>=.05,
              interval[0]>0,lex.get('guard_wrong',0)<=geo.get('guard_wrong',0) and lex.get('guard_correct',0)>=geo.get('guard_correct',0),
              cpu_gate(forward) and cpu_gate(backward)]
    return dict(started_at=started,completed_at=dt.datetime.now(dt.timezone.utc).isoformat(),
                pins=PINS,fit_rows=len(fit),test_rows=len(test),test_urls=len({r['url'] for r in test}),
                excluded={'fit':dict(ex_fit),'test':dict(ex_test)},gold_cardinality=dict(Counter(len(r['gold']) for r in test)),
                setup_cpu=setup,fit_cpu=fit_cpu,model_bytes={a:m.coef_.nbytes+m.intercept_.nbytes for a,m in models.items()},
                forward=forward,reverse=backward,best_baseline=best,paired_ci=interval,gates=gates,
                adoption_gates=adoption,adoption=all(gates+adoption),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__=='__main__':
    result=run(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result))
