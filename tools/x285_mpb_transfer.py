"""Recreate X283 classifiers, verify frozen scores, and test UMWP transfer."""
import argparse,base64,gzip,hashlib,json,pickle,re,time
from pathlib import Path
from collections import defaultdict
import sklearn

from tools.x271_model_probe import ROOT
from tools.x283_mpb_detector import load,style,metrics,evaluate
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion,make_pipeline
from sklearn.preprocessing import StandardScaler

PIN='e8840e8383357238a08e9c5028e4758ceceb369e1db31c64678b0f851c9c9e73'
ARCHIVE='a70cedb6bd52d9d50289f262b1ca806b2d77d50aa0b2ec6cd4e315c48d2f4ea0'


def normal(s):return re.sub('[^a-z0-9]+','',s.casefold())


def load_external(path,mpb):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==PIN
    original=[json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    data={r['id']:r for r in original}
    assert len(original)==len(data)==5200
    assert sum(r['answerable'] is True for r in data.values())==2600
    excluded=0;rows=[];used=set();known={normal(r['text']) for r in mpb}
    for missing in original:
        if missing['answerable'] is True:continue
        assert missing['answerable'] is False and len(missing['relevant_ids'])==1
        o=data[missing['relevant_ids'][0]]
        assert o['answerable'] is True and o['source']==missing['source'] and o['id'] not in used and missing['category'] in range(1,6)
        used.add(o['id'])
        if any(normal(r['question']) in known for r in (o,missing)):excluded+=1;continue
        for label,r in enumerate((o,missing)):
            text=r['question'].strip()
            rows.append(dict(pair=str(o['id']),id=r['id'],label=label,source=r['source'],category=missing['category'],text=text,text_sha=hashlib.sha256(text.encode()).hexdigest()))
    assert len(used)==2600 and len(rows)==2*(2600-excluded)
    return rows,dict(raw=5200,pairs=2600,overlap_excluded=excluded,duplicates=5200-len({r['question'].strip() for r in original}))


def split_metrics(ds):
    return dict(overall=metrics(ds),sources={s:metrics([r for r in ds if r['source']==s]) for s in sorted({r['source'] for r in ds})},categories={str(c):metrics([r for r in ds if r['category']==c]) for c in sorted({r['category'] for r in ds})},missing_or_ambiguous=metrics([r for r in ds if r['category'] in (1,2)]))


def run(mpb_path,source,out):
    mpb=load(mpb_path);train=[r for r in mpb if r['split']=='train'];external,counts=load_external(source,mpb)
    a=(ROOT/'runs/X283-heldout-001/report.json.gz.b64').read_bytes();assert hashlib.sha256(a).hexdigest()==ARCHIVE
    frozen=json.loads(gzip.decompress(base64.b64decode(a)));assert sklearn.__version__==frozen['sklearn']
    reports={}
    for name in ('style','lexical'):
        model=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=1000,random_state=42)) if name=='style' else make_pipeline(FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),min_df=2,sublinear_tf=True)),('char',TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2,sublinear_tf=True))]),LogisticRegression(C=1,max_iter=1000,random_state=42))
        transform=style if name=='style' else lambda x:x
        c,w=time.process_time(),time.monotonic()
        model.fit(transform([r['text'] for r in train]),[r['label'] for r in train])
        fit=dict(cpu_s=time.process_time()-c,wall_s=time.monotonic()-w)
        matched=0;maxdiff=0.
        for split in ('validation','heldout'):
            ds=[r for r in mpb if r['split']==split]
            probs=model.predict_proba(transform([r['text'] for r in ds]))[:,1]
            target={(r['pair'],r['label']):r for r in frozen['reports'][name]['arms']['calibrated'][split]['decisions']}
            threshold=frozen['reports'][name]['threshold']
            for r,s in zip(ds,probs,strict=True):
                f=target[r['pair'],r['label']]
                delta=abs(s-f['score']);assert delta<=1e-10 and int(s>=threshold)==f['prediction']
                matched+=1;maxdiff=max(maxdiff,delta)
        c,w=time.process_time(),time.monotonic()
        scores=model.predict_proba(transform([r['text'] for r in external]))[:,1]
        timing=dict(cpu_s=time.process_time()-c,wall_s=time.monotonic()-w)
        rec=dict(fit=fit,timing=timing,model_bytes=len(pickle.dumps(model)),frozen_scores_matched=matched,max_score_delta=maxdiff,threshold=threshold,arms={})
        for arm,t in [('fixed',.5),('calibrated',threshold)]:
            ds=evaluate(external,scores,t);rec['arms'][arm]=dict(metrics=split_metrics(ds),decisions=ds)
        reports[name]=rec
    a,b=(reports[k]['arms']['calibrated']['metrics']['overall'] for k in ('style','lexical'));n=b['pairs']
    gate=dict(pair_gain=10*(b['correct_pairs']-a['correct_pairs'])>=n,no_extra_false_answer=b['false_answer']<=a['false_answer'],hold_rate=10*b['true_hold']>=9*n,allow_rate=5*b['true_allow']>=4*n)
    result=dict(source_sha=PIN,counts=counts,sklearn=sklearn.__version__,reports=reports,gates=gate,passed=all(gate.values()))
    out.mkdir(parents=True,exist_ok=True);(out/'report.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(json.dumps(dict(style=a,lexical=b,gates=gate,counts=counts)))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mpb',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.mpb,a.source,a.output)
