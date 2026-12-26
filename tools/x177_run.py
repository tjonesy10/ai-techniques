"""Privileged two-cell order diagnosis; no gold order in inference features."""
import argparse, collections, gzip, hashlib, json, pathlib, pickle, re, resource, time, zipfile
from fractions import Fraction
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits
from .x172_run import STOP,TOK
from .x176_run import paths,question_text
ROOT=pathlib.Path(__file__).resolve().parents[1]
FORM=re.compile(r'^=\s*(?:\(\s*)?(\$?[A-Z]+\$?\d+)\s*([-/])\s*(\$?[A-Z]+\$?\d+)\s*(?:\))?$',re.I)
COORD=re.compile(r'^\(\s*(\d+)\s*,\s*(\d+)\s*\)$')
NUM=re.compile(r'^[-+]?(?:\d+(?:\.\d*)?|\.\d+)%?$')
CUES=('than','versus','compared','of','among','between','and','per','from','to','as')
def number(s):
    s=str(s).strip().replace(',','')
    if not NUM.fullmatch(s):raise ValueError('not decimal')
    return Fraction(s[:-1])/100 if s.endswith('%') else Fraction(s)
def extract(q,t):
    fs=q['answer_formulas']
    if len(fs)!=1:return None,'not_single_formula'
    if not isinstance(fs[0],str):return None,'unsupported_formula'
    f=fs[0].strip();m=FORM.fullmatch(f)
    if not m or f.count('(')!=f.count(')'):return None,'unsupported_formula'
    refs=[m[1].replace('$','').upper(),m[3].replace('$','').upper()]
    coords=[];vals=[]
    for ref in refs:
        hit=COORD.fullmatch(q['reference_cells_map'].get(ref,''))
        if not hit:return None,'missing_reference'
        r,c=map(int,hit.groups())
        if r>=len(t['texts']) or c>=len(t['texts'][r]) or not str(t['texts'][r][c]).strip():return None,'missing_cell'
        try:v=number(t['texts'][r][c])
        except ValueError:return None,'unsupported_numeric'
        coords.append((r,c));vals.append(v)
    if coords[0]==coords[1]:return None,'duplicate_coordinate'
    if m[2]=='/' and vals[1]==0:return None,'zero_denominator'
    return (tuple(coords),m[2]),'eligible'
def path_tokens(t,coord,rp,cp):
    i,j=coord;tab=t['texts'];positions=rp.get(i,((i,0),))+cp.get(j,((0,j),))
    return set(TOK.findall(' '.join(str(tab[r][c]) for r,c in positions if (r,c)!=coord and c<len(tab[r])).lower()))-STOP
def input_pair(q,t,coords,op):
    tab=t['texts'];rp=paths(t['left_root'],0,tab);cp=paths(t['top_root'],1,tab);words=TOK.findall(q.lower())
    both=[path_tokens(t,c,rp,cp) for c in coords];tokens=[both[0]-both[1],both[1]-both[0]]
    vals=[number(tab[r][c]) for r,c in coords]
    return words,tokens,vals,coords,op
def features(words,tokens,vals,coords,op):
    def sgn(x):return int(x>0)-int(x<0)
    pos=[[i for i,w in enumerate(words) if w in d] for d in tokens];n=max(1,len(words))
    feats=[int(op=='/'),sgn(vals[0]-vals[1]),sgn(coords[0][0]-coords[1][0]),sgn(coords[0][1]-coords[1][1]),int(coords[0][0]==coords[1][0]),int(coords[0][1]==coords[1][1])]
    for d,p in zip(tokens,pos):
        feats.extend([len(set(words)&d)/max(1,len(d)),len(set(words)&d)/max(1,len(set(words))),min(p,default=n)/n,sum(p)/(len(p)*n) if p else 1.])
    for cue in CUES:
        idx=words.index(cue) if cue in words else None
        for p in pos:
            feats.extend([sum(i<idx for i in p)/max(1,len(p)) if idx is not None else 0.,sum(i>=idx for i in p)/max(1,len(p)) if idx is not None else 0.])
    return feats
def reverse(inp):
    words,ts,vs,cs,op=inp;return words,ts[::-1],vs[::-1],cs[::-1],op
def baselines(inp):
    words,ts,vs,cs,op=inp;n=len(words)
    first=[min((i for i,w in enumerate(words) if w in d),default=n) for d in ts]
    return {'canonical':0,'numeric':int(vs[1]>vs[0]),'mention':int(first[1]<first[0])}
def main():
    p=argparse.ArgumentParser();p.add_argument('hitab',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X177-heldout-001/source-manifest.json').read_text())
    for n,h in pin['hashes'].items():assert hashlib.sha256((a.hitab/n).read_bytes()).hexdigest()==h
    splits={k:[json.loads(s) for s in (a.hitab/('train_samples.jsonl' if k=='train' else 'test_samples_qualitycheck.jsonl')).read_text().splitlines()] for k in ('train','test')}
    assert len(splits['train'])==7417 and len(splits['test'])==1584 and not({q['table_id'] for q in splits['train']}&{q['table_id'] for q in splits['test']})
    counts={k:collections.Counter() for k in splits};X=[];Y=[];rows=[]
    with zipfile.ZipFile(a.hitab/'tables.zip') as z,threadpool_limits(limits=1):
        fit0=time.perf_counter()
        for q in splits['train']:
            t=json.loads(z.read('tables/raw/'+q['table_id']+'.json'));x,reason=extract(q,t);counts['train'][reason]+=1
            if x is None:continue
            ordered,op=x;coords=tuple(sorted(ordered));inp=input_pair(question_text(q['question']),t,coords,op)
            label=int(ordered[0]==coords[0]);X.extend([features(*inp),features(*reverse(inp))]);Y.extend([label,1-label])
        model=make_pipeline(StandardScaler(),LogisticRegression(C=1,random_state=2026,max_iter=300,solver='lbfgs'));model.fit(np.asarray(X),np.asarray(Y));fit=time.perf_counter()-fit0
        score0=time.perf_counter()
        for q in splits['test']:
            t=json.loads(z.read('tables/raw/'+q['table_id']+'.json'));x,reason=extract(q,t);counts['test'][reason]+=1
            if x is None:rows.append({'id':q['id'],'status':reason});continue
            ordered,op=x;coords=tuple(sorted(ordered));inp=input_pair(question_text(q['question']),t,coords,op)
            f=np.asarray([features(*inp),features(*reverse(inp))]);a0,a1=model.predict_proba(f)[:,1]
            s=round(float((a0+1-a1)/2),10);ds=baselines(inp);ds['learned']=int(s<.5);ds['selective']=ds['learned'] if max(s,1-s)>=.8 else None
            rows.append({'id':q['id'],'status':'eligible','coords':coords,'op':op,'decisions':ds,'p':[round(float(a0),12),round(float(a1),12)],'s':s})
        score=time.perf_counter()-score0
    raw=json.dumps(rows,sort_keys=True,separators=(',',':')).encode();a.out.mkdir(parents=True,exist_ok=True);(a.out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    tb=dict(census={k:dict(v) for k,v in counts.items()},fit_s=fit,score_s=score,total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,feature_dims=len(X[0]),training_orientations=len(Y),model_pickle_bytes=len(pickle.dumps(model,protocol=5)),model_sha256=hashlib.sha256(pickle.dumps(model,protocol=5)).hexdigest(),receipt_sha256=hashlib.sha256(raw).hexdigest());(a.out/'timing.json').write_text(json.dumps(tb,indent=2)+'\n');print(tb)
if __name__=='__main__':main()
