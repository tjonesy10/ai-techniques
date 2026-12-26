"""X283: train cheap missing-premise detector on paired external examples."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import pickle
import re
import time

import numpy as np
import pyarrow.parquet as pq
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.preprocessing import StandardScaler

EXPECTED = 'd40da56d024a93fbfd8c71e5b5482ec756675105e49cbea71019dc7b00760ce2'
THRESHOLDS = [i / 100 for i in range(20,81,5)]


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def load(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == EXPECTED
    groups = defaultdict(list)
    rows = pq.read_table(path).to_pylist()
    assert len(rows) == 274
    seen = [set(),set()]
    for r in rows:
        e = r['extra_info']
        original, missing = (e[k].strip() for k in ('original_problem','problem'))
        assert original and missing and original != missing
        assert r['reward_model']['ground_truth'] == '[UNCERTAIN]'
        for i,t in enumerate((original,missing)):
            assert t not in seen[i]
            seen[i].add(t)
        key = sha(original)
        groups[e['hacking_method']].append((sha('x283-mpb-v1:'+original), key, original, missing))
    out = []
    for cat,group in sorted(groups.items()):
        group.sort()
        for j,(_,key,ori,mis) in enumerate(group):
            split = 'train' if j < 3*len(group)//5 else 'validation' if j < 3*len(group)//5+len(group)//5 else 'heldout'
            for y,t in enumerate((ori,mis)):
                out.append(dict(pair=key,label=y,category=cat,split=split,text=t,text_sha=sha(t)))
    return out


def style(texts):
    out = []
    for t in texts:
        nums = re.findall(r'\d+',t)
        out.append([len(t),len(t.split()),sum(c.isdigit() for c in t),len(nums),len(set(nums)),sum(not c.isalnum() and not c.isspace() for c in t),sum(c.isupper() for c in t),sum(not c.isascii() for c in t)])
    return np.array(out,dtype=float)


def metrics(rows):
    by_pair = defaultdict(list)
    for r in rows:
        by_pair[r['pair']].append(r)
    assert all(len(p)==2 and {r['label'] for r in p}=={0,1} for p in by_pair.values())
    true_allow = sum(r['label']==0 and r['prediction']==0 for r in rows)
    true_hold = sum(r['label']==1 and r['prediction']==1 for r in rows)
    n = len(by_pair)
    return dict(pairs=n,correct_pairs=sum(all(r['label']==r['prediction'] for r in p) for p in by_pair.values()),true_allow=true_allow,true_hold=true_hold,false_answer=n-true_hold,false_hold=n-true_allow,balanced_accuracy=(true_allow+true_hold)/(2*n))


def evaluate(rows,scores,t):
    return [{**{k:v for k,v in r.items() if k!='text'},'score':float(s),'prediction':int(s>=t)} for r,s in zip(rows,scores,strict=True)]


def calibrate(rows,scores):
    def key(t):
        m=metrics(evaluate(rows,scores,t))
        return (2*m['false_answer']+m['false_hold'],abs(50-round(t*100)),t)
    return min(THRESHOLDS,key=key)


def run(source,out):
    started=time.monotonic()
    rows=load(source)
    phase={p:[r for r in rows if r['split']==p] for p in ('train','validation','heldout')}
    reports={}
    for name in ('style','lexical'):
        model=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=1000,random_state=42)) if name=='style' else make_pipeline(FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),min_df=2,sublinear_tf=True)),('char',TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2,sublinear_tf=True))]),LogisticRegression(C=1,max_iter=1000,random_state=42))
        transform=style if name=='style' else lambda x:x
        c,w=time.process_time(),time.monotonic()
        model.fit(transform([r['text'] for r in phase['train']]),[r['label'] for r in phase['train']])
        fit=dict(cpu_s=time.process_time()-c,wall_s=time.monotonic()-w)
        score, timing={},{}
        for split in ('validation','heldout'):
            c,w=time.process_time(),time.monotonic()
            score[split]=model.predict_proba(transform([r['text'] for r in phase[split]]))[:,1]
            timing[split]=dict(cpu_s=time.process_time()-c,wall_s=time.monotonic()-w)
        threshold=calibrate(phase['validation'],score['validation'])
        rec=dict(fit=fit,score_timing=timing,model_bytes=len(pickle.dumps(model)),threshold=threshold,arms={})
        for arm,t in [('fixed',.5),('calibrated',threshold)]:
            arm_report={}
            for split in ('validation','heldout'):
                decisions=evaluate(phase[split],score[split],t)
                arm_report[split]=dict(metrics=metrics(decisions),categories={cat:metrics([r for r in decisions if r['category']==cat]) for cat in sorted({r['category'] for r in decisions})},decisions=decisions)
            rec['arms'][arm]=arm_report
        reports[name]=rec
    a=reports['style']['arms']['calibrated']['heldout']['metrics']; b=reports['lexical']['arms']['calibrated']['heldout']['metrics']; n=b['pairs']
    gate=dict(pair_gain=(b['correct_pairs']-a['correct_pairs'])/n>=.10,no_extra_false_answer=b['false_answer']<=a['false_answer'],hold_rate=b['true_hold']/n>=.90,allow_rate=b['true_allow']/n>=.80)
    report=dict(source_sha=EXPECTED,sklearn=sklearn.__version__,splits={k:len(v)//2 for k,v in phase.items()},groups=[{k:v for k,v in r.items() if k!='text'} for r in rows],reports=reports,gate=gate,passed=all(gate.values()),wall_s=time.monotonic()-started)
    out.mkdir(parents=True,exist_ok=True)
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(splits=report['splits'],gate=gate,style=a,lexical=b)))
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.source,a.output)
