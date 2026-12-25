"""Train cheap expression-direction specialists on MAWPS only; freeze weights and dev gates."""
import argparse,csv,hashlib,json,re,sys,time,platform
from fractions import Fraction
from pathlib import Path
import numpy as np
import sklearn
from scipy.sparse import hstack
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.svm import LinearSVC
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"svamp_selection"))
from fixtures import candidates,source_eq,read,NUM,TYPES,selected
from verify import heuristic
TRAIN_HASH="0674253e6099813cefbb1d6eae3d2dc784ab6ebfdaf8755f6ebb4b99fc1f6ebe"
DEV_HASH="bad59cff796b01a87363ea970f1fa80c15f56ff5f4388143aadbdc3feaf5f990"
LABELS=("add","sub01","sub10","mul","div01","div10")
ARMS=("body_word","full_word","full_word_char")
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def norm(s):return " ".join(re.findall(r"number\d+|[a-z]+|[^\w\s]",s.lower()))
def make_text(body,question,ns,full):
    body=norm(body);question=norm(question)
    direction=" num0greater" if ns[0]>ns[1] else " num1greater"
    return body+" "+(" questionmarker "+question if full else "")+direction
def training(path,expected):
    assert digest(path)==expected;rows=[]
    for i,r in enumerate(csv.DictReader(open(path))):
        eq=r["Equation"].split();ns=list(map(Fraction,r["Numbers"].split()))
        if len(ns)!=2 or len(eq)!=3 or set(eq[1:])!={"number0","number1"} or eq[0] not in "+-*/" or not all(n>0 for n in ns) or ns[0]==ns[1] or sorted(re.findall(r"number\d+",r["Body"]))!=["number0","number1"] or re.search(r"number\d+",r["Ques_Statement"]):continue
        op=eq[0];forward=eq[1]=="number0"
        label={"+":"add","*":"mul","-":"sub01" if forward else "sub10","/":"div01" if forward else "div10"}[op]
        values=[ns[0]+ns[1],ns[0]-ns[1],ns[1]-ns[0],ns[0]*ns[1],ns[0]/ns[1],ns[1]/ns[0]]
        if abs(float(values[LABELS.index(label)])-float(r["Answer"]))>1e-6:continue
        rows.append(dict(id=i,body=r["Body"],question=r["Ques_Statement"],nums=ns,label=label,gold=values[LABELS.index(label)],values=values))
    return rows
def key(r):return make_text(r["body"],r["question"],r["nums"],True)
def external(path,excluded,training_keys):
    rows=read(path);out=[];x50,_=selected(rows);skip={r["ID"] for r in x50};assert skip==set(excluded)
    for r in rows:
        if r["ID"] in skip or r["Type"] not in TYPES or re.search(r"\d",r["Question"]):continue
        try:
            cs=candidates(r);a,b,gold=source_eq(r["Equation"])
            ns=list(map(Fraction,re.findall(NUM,r["Body"])))
            if sorted((a,b))!=sorted(ns) or abs(float(gold)-float(r["Answer"]))>1e-7 or gold not in [x[1] for x in cs]:continue
        except (ValueError,AssertionError,ZeroDivisionError,SyntaxError):continue
        idx=iter(range(2));body=re.sub(NUM,lambda m:"number"+str(next(idx)),r["Body"])
        d=dict(id=r["ID"],body=body,question=r["Question"],nums=ns,gold=gold,values=[x[1] for x in cs],type=r["Type"],source=r)
        if key(d) in training_keys:continue
        out.append(d)
    return out
def features(rows,arm):
    texts=[make_text(r["body"],r["question"],r["nums"],arm!="body_word") for r in rows]
    word=HashingVectorizer(n_features=16384,alternate_sign=False,ngram_range=(1,2),norm="l2").transform(texts)
    if arm=="full_word_char":
        char=HashingVectorizer(n_features=32768,alternate_sign=False,analyzer="char",ngram_range=(3,5),norm="l2").transform(texts)
        return hstack([word,char],format="csr")
    return word
def predict(coef,intercept,classes,rows,arm):
    start=time.perf_counter();x=features(rows,arm);logits=x@coef.T+intercept;elapsed=time.perf_counter()-start
    ordered=np.argsort(-logits,axis=1,kind="stable")
    results=[]
    for r,scores,rank in zip(rows,logits,ordered):
        lab=classes[rank[0]];val=r["values"][LABELS.index(lab)]
        results.append(dict(id=r["id"],arm=arm,label=lab,margin=float(scores[rank[0]]-scores[rank[1]]),scores=[float(v) for v in scores],correct=val==r["gold"]))
    return results,elapsed
def choose(rows):
    # Freeze greatest coverage at >=90% accepted accuracy and >=20% coverage on source dev.
    # If no threshold qualifies, return null and abstain on all.
    options=[]
    for threshold in (0.,.1,.25,.5,.75,1.,1.25,1.5,2.,2.5,3.):
        acc=[r for r in rows if r["margin"]>=threshold];good=sum(r["correct"] for r in acc)
        if len(acc)>=.2*len(rows) and good>=.9*len(acc):options.append((len(acc),-threshold,threshold,good))
    return max(options)[2] if options else None
def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("fit","test"))
    for k in ("train","dev","svamp","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--frozen",type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    tr=training(a.train,TRAIN_HASH);dv0=training(a.dev,DEV_HASH);keys={key(r) for r in tr};dv=[r for r in dv0 if key(r) not in keys]
    if a.stage=="fit":
        info=dict(train=len(tr),dev=len(dv),dev_exact_overlap_excluded=len(dv0)-len(dv),train_sha=TRAIN_HASH,dev_sha=DEV_HASH,sklearn=sklearn.__version__,python=platform.python_version(),arms={})
        with (a.out/"dev_receipts.jsonl").open("w") as out:
            for arm in ARMS:
                t=time.perf_counter();x=features(tr,arm);model=LinearSVC(C=1.,random_state=51,dual="auto",max_iter=3000).fit(x,[r["label"] for r in tr]);fit=time.perf_counter()-t
                classes=list(model.classes_);assert set(classes)==set(LABELS)
                rows,elapsed=predict(model.coef_,model.intercept_,classes,dv,arm);threshold=choose(rows)
                pth=a.out/(arm+".npz");np.savez_compressed(pth,coef=model.coef_,intercept=model.intercept_,classes=np.array(classes))
                for r in rows:
                    r["accepted"]=threshold is not None and r["margin"]>=threshold;out.write(json.dumps(r,separators=(",",":"))+"\n")
                info["arms"][arm]=dict(threshold=threshold,dev_correct=sum(r["correct"] for r in rows),dev_accepted=sum(r["accepted"] for r in rows),dev_correct_accepted=sum(r["accepted"] and r["correct"] for r in rows),fit_seconds=fit,dev_score_seconds=elapsed,weight_bytes=pth.stat().st_size,weight_sha256=digest(pth),classes=classes)
        (a.out/"frozen.json").write_text(json.dumps(info,indent=2)+"\n");print(json.dumps(info,indent=2))
    else:
        assert a.frozen and a.frozen.is_file();info=json.loads(a.frozen.read_text())
        excluded=[r["ID"] for r in selected(read(a.svamp))[0]]
        tests=external(a.svamp,excluded,keys|{key(r) for r in dv0})
        runtime=dict(test_cases=len(tests),excluded_x50=len(excluded),frozen_sha256=digest(a.frozen),score_seconds={})
        with (a.out/"test_receipts.jsonl").open("w") as out:
            for arm in ARMS:
                meta=info["arms"][arm];pth=a.frozen.parent/(arm+".npz");assert digest(pth)==meta["weight_sha256"]
                w=np.load(pth,allow_pickle=False);rows,elapsed=predict(w["coef"],w["intercept"],list(w["classes"]),tests,arm);runtime["score_seconds"][arm]=elapsed
                for r,t in zip(rows,tests):
                    r["accepted"]=meta["threshold"] is not None and r["margin"]>=meta["threshold"];r["type"]=t["type"];out.write(json.dumps(r,separators=(",",":"))+"\n")
        (a.out/"runtime.json").write_text(json.dumps(runtime,indent=2)+"\n");print(json.dumps(runtime,indent=2))
if __name__=="__main__":main()
