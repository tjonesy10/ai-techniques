"""Pinned 24-row, label-stratified SVAMP diagnostic, no author answer in model prompt."""
import hashlib,json,re,ast,operator
from fractions import Fraction
from pathlib import Path
DATA_SHA="5be77703a6d891ae476d7c082787ad361392aa02453b132516cdd5f4e7934e3e"
MODEL_SHA="74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
TYPES=("Addition","Subtraction","Multiplication","Common-Division")
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
NUM=r"(?<![\w.])\d+(?:\.\d+)?(?![\w.])"
def val(n):
    if isinstance(n,ast.Constant) and type(n.value) in (float,int): return Fraction(str(n.value))
    raise ValueError("not a positive numeric literal")
def source_eq(text):
    n=ast.parse(text.strip(),mode="eval").body
    if not isinstance(n,ast.BinOp) or type(n.op) not in OPS:raise ValueError("not one binary op")
    a,b=val(n.left),val(n.right)
    return a,b,OPS[type(n.op)](a,b)
def read(path):
    raw=Path(path).read_bytes();assert hashlib.sha256(raw).hexdigest()==DATA_SHA
    return json.loads(raw)
def candidates(row):
    ns=re.findall(NUM,row["Body"]);assert len(ns)==2
    a,b=map(Fraction,ns);assert a>0 and b>0 and a!=b
    labels=[f"{ns[0]} + {ns[1]}",f"{ns[0]} - {ns[1]}",f"{ns[1]} - {ns[0]}",f"{ns[0]} * {ns[1]}",f"{ns[0]} / {ns[1]}",f"{ns[1]} / {ns[0]}"]
    return list(zip(labels,(a+b,a-b,b-a,a*b,a/b,b/a)))
def selected(rows):
    groups={t:[] for t in TYPES}
    for r in rows:
        if r["Type"] not in groups or re.search(r"\d",r["Question"]):continue
        try:
            choices=candidates(r);a,b,gold=source_eq(r["Equation"])
            if sorted((a,b))!=sorted(map(Fraction,re.findall(NUM,r["Body"]))):continue
            if abs(float(gold)-float(r["Answer"]))>1e-7 or gold not in [x[1] for x in choices]:continue
        except (ValueError,AssertionError,ZeroDivisionError,SyntaxError):continue
        groups[r["Type"]].append(r)
    output=[]
    for t,items in groups.items():
        items.sort(key=lambda r:int(r["ID"].split("-")[1]));assert len(items)>=6
        output.extend(items[((2*k+1)*len(items))//12] for k in range(6))
    assert len({r["ID"] for r in output})==24
    return output,{t:len(rs) for t,rs in groups.items()}
def fixture(r,arm,order):
    opts=candidates(r)
    if order=="reverse":opts=opts[::-1]
    labels=dict(zip("ABCDEF",[x[0] for x in opts]))
    visible=r["Body"]+(" "+r["Question"] if arm=="full" else "")
    p="Choose the arithmetic expression that answers the question about the situation. Return one letter only. If the question is absent, make your best guess.\nSituation: "+visible+"\nExpressions:\n"+"\n".join(k+": "+v for k,v in labels.items())+"\nAnswer:"
    gold=source_eq(r["Equation"])[2];gold_labels=[k for k,x in zip(labels,opts) if x[1]==gold]
    return p,labels,gold_labels
def qwen_prompt(p):
    return "<|im_start|>system\nYou are a careful arithmetic expression selector.<|im_end|>\n<|im_start|>user\n"+p+"<|im_end|>\n<|im_start|>assistant\n"
if __name__=="__main__":
    import sys
    rs,count=selected(read(sys.argv[1]));print(json.dumps({"eligible":count,"ids":[r["ID"] for r in rs]},indent=2))
