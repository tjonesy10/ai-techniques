"""Independent source filtering, class-to-arithmetic execution, gate and receipt audit."""
import argparse,ast,collections,copy,csv,hashlib,json,math,re
from fractions import Fraction
from pathlib import Path
from itertools import product
LABELS=("add","sub01","sub10","mul","div01","div10")
ARMS=("body_word","full_word","full_word_char")
X50=set("chal-201 chal-369 chal-563 chal-655 chal-765 chal-925 chal-90 chal-289 chal-455 chal-630 chal-767 chal-916 chal-22 chal-85 chal-153 chal-248 chal-446 chal-895 chal-127 chal-227 chal-367 chal-527 chal-733 chal-937".split())
TYPES={"Addition","Subtraction","Multiplication","Common-Division"}
NUM=r"(?<![\w.])\d+(?:\.\d+)?(?![\w.])"
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def arithmetic(a,b):
    return dict(zip(LABELS,[a+b,a-b,b-a,a*b,a/b,b/a]))
def normalize(s):return " ".join(re.findall(r"number\d+|[a-z]+|[^\w\s]",s.lower()))
def key(body,q,a,b):return normalize(body)+"  questionmarker "+normalize(q)+(" num0greater" if a>b else " num1greater")
def source_train(path):
    rows={}
    for i,r in enumerate(csv.DictReader(open(path))):
        fields=r["Numbers"].split(); eq=r["Equation"].split()
        if len(fields)!=2 or len(eq)!=3 or set(eq[1:])!={"number0","number1"} or eq[0] not in "+-*/":continue
        a,b=map(Fraction,fields)
        if a<=0 or b<=0 or a==b or sorted(re.findall(r"number\d+",r["Body"]))!=["number0","number1"] or re.search(r"number\d+",r["Ques_Statement"]):continue
        u,v=(a,b) if eq[1]=="number0" else (b,a)
        gold={"+":lambda:u+v,"-":lambda:u-v,"*":lambda:u*v,"/":lambda:u/v}[eq[0]]()
        if abs(float(gold)-float(r["Answer"]))>1e-6:continue
        rows[i]=dict(values=arithmetic(a,b),gold=gold,key=key(r["Body"],r["Ques_Statement"],a,b))
    return rows
def source_test(path,keys):
    out={}
    for r in json.loads(Path(path).read_text()):
        if r["ID"] in X50 or r["Type"] not in TYPES or re.search(r"\d",r["Question"]):continue
        n=re.findall(NUM,r["Body"])
        if len(n)!=2:continue
        a,b=map(Fraction,n)
        if a<=0 or b<=0 or a==b:continue
        e=ast.parse(r["Equation"].strip(),mode="eval").body
        if not isinstance(e,ast.BinOp) or not isinstance(e.left,ast.Constant) or not isinstance(e.right,ast.Constant) or type(e.left.value) not in (float,int) or type(e.right.value) not in (float,int):continue
        u,v=Fraction(str(e.left.value)),Fraction(str(e.right.value))
        if sorted([u,v])!=sorted([a,b]):continue
        if isinstance(e.op,ast.Add):gold=u+v
        elif isinstance(e.op,ast.Sub):gold=u-v
        elif isinstance(e.op,ast.Mult):gold=u*v
        elif isinstance(e.op,ast.Div):gold=u/v
        else:continue
        values=arithmetic(a,b)
        if abs(float(gold)-float(r["Answer"]))>1e-7 or gold not in values.values():continue
        positions=iter([0,1]);body=re.sub(NUM,lambda _:f"number{next(positions)}",r["Body"])
        if key(body,r["Question"],a,b) in keys:continue
        q=r["Question"].lower();s=r["Body"].lower()
        if re.search(r"\b(left|remain|more than|fewer|less|difference|discount)\b",q):heur=abs(a-b)
        elif re.search(r"\b(each|per|apiece)\b",q):heur=max(a,b)/min(a,b)
        elif re.search(r"\b(each|every|per|times)\b",s) and re.search(r"\b(total|all|altogether|how many|how much)\b",q):heur=a*b
        elif re.search(r"\b(gave|lost|spent|sold|discount|less|ate|left)\b",s):heur=abs(a-b)
        else:heur=a+b
        out[r["ID"]]=dict(values=values,gold=gold,type=r["Type"],heuristic_correct=heur==gold,majority_correct=a+b==gold)
    return out
def threshold(rows):
    valid=[]
    for x in (0,.1,.25,.5,.75,1.,1.25,1.5,2.,2.5,3.):
        keep=[r for r in rows if r["margin"]>=x]
        if len(keep)>=.2*len(rows) and sum(r["correct"] for r in keep)>=.9*len(keep):valid.append((len(keep),-x,x))
    return max(valid)[2] if valid else None
def score(rows,expected,frozen,mode):
    assert len(rows)==len(expected)*len(ARMS);seen=set();counts={}
    for r in rows:
        arm=r["arm"];idx=r["id"];assert arm in ARMS and idx in expected and (arm,idx) not in seen;seen.add((arm,idx))
        src=expected[idx];meta=frozen["arms"][arm];classes=meta["classes"];scores=r["scores"]
        assert len(scores)==6 and set(classes)==set(LABELS) and all(math.isfinite(s) for s in scores)
        rank=sorted(range(6),key=lambda i:(-scores[i],i));label=classes[rank[0]]
        assert label==r["label"] and abs(r["margin"]-(scores[rank[0]]-scores[rank[1]]))<1e-10
        correct=src["values"][label]==src["gold"];assert r["correct"]==correct
        assert r["accepted"]==(meta["threshold"] is not None and r["margin"]>=meta["threshold"])
        groups=("all",src["type"]) if mode=="test" else ("all",)
        for group in groups:
            v=counts.setdefault(arm+"|"+group,dict(cases=0,correct=0,accepted=0,correct_accepted=0,wrong_accepted=0,heuristic_correct=0,majority_correct=0))
            v["cases"]+=1;v["correct"]+=correct;v["accepted"]+=r["accepted"];v["correct_accepted"]+=correct and r["accepted"];v["wrong_accepted"]+=not correct and r["accepted"]
            v["heuristic_correct"]+=src.get("heuristic_correct",False);v["majority_correct"]+=src.get("majority_correct",False)
    assert seen==set(product(ARMS,expected))
    if mode=="dev":
        for arm in ARMS:assert threshold([r for r in rows if r["arm"]==arm])==frozen["arms"][arm]["threshold"]
    return counts
def main():
    p=argparse.ArgumentParser()
    for k in ("train","dev","svamp","frozen","dev-receipts","test-receipts"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();assert digest(a.train)=="0674253e6099813cefbb1d6eae3d2dc784ab6ebfdaf8755f6ebb4b99fc1f6ebe";assert digest(a.dev)=="bad59cff796b01a87363ea970f1fa80c15f56ff5f4388143aadbdc3feaf5f990";assert digest(a.svamp)=="5be77703a6d891ae476d7c082787ad361392aa02453b132516cdd5f4e7934e3e"
    tr=source_train(a.train);dv0=source_train(a.dev);keys={r["key"] for r in tr.values()};dv={i:r for i,r in dv0.items() if r["key"] not in keys};ts=source_test(a.svamp,keys|{r["key"] for r in dv0.values()})
    frozen=json.loads(a.frozen.read_text());assert len(tr)==frozen["train"] and len(dv)==frozen["dev"]
    dev=[json.loads(l) for l in a.dev_receipts.read_text().splitlines()];test=[json.loads(l) for l in a.test_receipts.read_text().splitlines()]
    d=score(dev,dv,frozen,"dev");t=score(test,ts,frozen,"test");n=0
    for bad in ("omit","label","score","accept","margin"):
        rows=copy.deepcopy(test)
        if bad=="omit":rows.pop()
        elif bad=="label":rows[0]["label"]="bogus"
        elif bad=="score":rows[0]["correct"]=not rows[0]["correct"]
        elif bad=="accept":rows[0]["accepted"]=not rows[0]["accepted"]
        else:rows[0]["margin"]+=1
        try:score(rows,ts,frozen,"test")
        except AssertionError:n+=1
        else:raise AssertionError(bad)
    print(json.dumps(dict(train=len(tr),dev=len(dv),dev_overlap=len(dv0)-len(dv),test=len(ts),test_exact_overlap_excluded=285-len(ts),dev_stats=d,test_stats=t,corruptions_rejected=n),indent=2))
if __name__=="__main__":main()
