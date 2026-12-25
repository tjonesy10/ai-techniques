"""Separate source arithmetic oracle and both model trace scorers; no model adapter imports."""
import argparse,ast,collections,copy,hashlib,itertools,json,math,re
from fractions import Fraction
from pathlib import Path
IDS="chal-201 chal-369 chal-563 chal-655 chal-765 chal-925 chal-90 chal-289 chal-455 chal-630 chal-767 chal-916 chal-22 chal-85 chal-153 chal-248 chal-446 chal-895 chal-127 chal-227 chal-367 chal-527 chal-733 chal-937".split()
DATA_SHA="5be77703a6d891ae476d7c082787ad361392aa02453b132516cdd5f4e7934e3e"
MODELS=("qwen","mdlm");ARMS=("full","body");ORDERS=("forward","reverse")
def numeric(expr):
    def inner(n):
        if isinstance(n,ast.Constant) and type(n.value) in (float,int):return Fraction(str(n.value))
        if not isinstance(n,ast.BinOp):raise ValueError("invalid AST")
        a,b=inner(n.left),inner(n.right)
        if isinstance(n.op,ast.Add):return a+b
        if isinstance(n.op,ast.Sub):return a-b
        if isinstance(n.op,ast.Mult):return a*b
        if isinstance(n.op,ast.Div):return a/b
        raise ValueError("bad op")
    return inner(ast.parse(expr,mode="eval").body)
def expected(t,arm,order,model):
    ns=re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w.])",t["Body"]);assert len(ns)==2
    a,b=ns;opts=[a+" + "+b,a+" - "+b,b+" - "+a,a+" * "+b,a+" / "+b,b+" / "+a]
    if order=="reverse":opts.reverse()
    labels=dict(zip("ABCDEF",opts));target=numeric(t["Equation"]);assert abs(float(target)-t["Answer"])<1e-7
    gold=[k for k,v in labels.items() if numeric(v)==target];assert gold
    prompt="Choose the arithmetic expression that answers the question about the situation. Return one letter only. If the question is absent, make your best guess.\nSituation: "+t["Body"]+(" "+t["Question"] if arm=="full" else "")+"\nExpressions:\n"+"\n".join(k+": "+v for k,v in labels.items())+"\nAnswer:"
    if model=="qwen":prompt="<|im_start|>system\nYou are a careful arithmetic expression selector.<|im_end|>\n<|im_start|>user\n"+prompt+"<|im_end|>\n<|im_start|>assistant\n"
    return labels,gold,prompt
def heuristic(t,arm,labels):
    body=t["Body"].lower();q=t["Question"].lower() if arm=="full" else ""
    # Fixed, intentionally crude question+body lexical rule, no training.
    ns=re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w.])",t["Body"]);a,b=map(Fraction,ns)
    if re.search(r"\b(left|remain|more than|fewer|less|difference|discount)\b",q):target=abs(a-b)
    elif re.search(r"\b(each|per|apiece)\b",q):target=max(a,b)/min(a,b)
    elif re.search(r"\b(each|every|per|times)\b",body) and re.search(r"\b(total|all|altogether|how many|how much)\b",q):target=a*b
    elif re.search(r"\b(gave|lost|spent|sold|discount|less|ate|left)\b",body):target=abs(a-b)
    else:target=a+b
    return next(k for k,v in labels.items() if numeric(v)==target)
def audit(rows,data):
    source={r["ID"]:r for r in data};seen={};counts=collections.defaultdict(lambda:{"correct":0,"calls":0,"seconds":0.,"tokens":0,"first_correct":0,"heuristic_correct":0})
    for r in rows:
        k=r["model"],r["id"],r["arm"],r["order"];assert k not in seen and k[0] in MODELS and k[1] in IDS and k[2] in ARMS and k[3] in ORDERS
        t=source[k[1]];labels,gold,p=expected(t,k[2],k[3],k[0]);assert r["options"]==labels and r["gold"]==gold and r["prompt_sha256"]==hashlib.sha256(p.encode()).hexdigest() and r["type"]==t["Type"]
        assert r["choice"] in labels and r["correct"]==(r["choice"] in gold) and r["cache_n"]==0 and r["truncated"] is False and 0<r["input_tokens"]<4090 and math.isfinite(r["seconds"]) and r["seconds"]>=0
        if k[0]=="mdlm":
            s=r["label_logits"];assert len(s)==6 and all(math.isfinite(x) for x in s) and r["choice"]=="ABCDEF"[max(range(6),key=lambda i:s[i])]
        seen[k]=r
        for group in ("all",t["Type"]):
            st=counts["|".join((k[0],k[2],group))];st["correct"]+=r["correct"];st["calls"]+=1;st["seconds"]+=r["seconds"];st["tokens"]+=r["input_tokens"];st["first_correct"]+=("A" in gold);st["heuristic_correct"]+=heuristic(t,k[2],labels) in gold
    assert set(seen)==set(itertools.product(MODELS,IDS,ARMS,ORDERS))
    for v in counts.values():v["seconds_per_correct"]=v["seconds"]/v["correct"] if v["correct"] else None
    paired={}
    for m in MODELS:
        pairs=[(seen[m,i,"full",o]["correct"],seen[m,i,"body",o]["correct"]) for i in IDS for o in ORDERS]
        paired[m]={"full_vs_body_wins":sum(x and not y for x,y in pairs),"losses":sum(y and not x for x,y in pairs),"ties":sum(x==y for x,y in pairs)}
        for arm in ARMS:
            pairs2=[(seen[m,i,arm,"forward"],seen[m,i,arm,"reverse"]) for i in IDS]
            paired[m][arm+"_both_correct"]=sum(a["correct"] and b["correct"] for a,b in pairs2)
            paired[m][arm+"_formula_flips"]=sum(a["options"][a["choice"]]!=b["options"][b["choice"]] for a,b in pairs2)
    return dict(cases=len(IDS),calls=len(rows),stats=dict(counts),paired=paired)
def main():
    p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("qwen",type=Path);p.add_argument("mdlm",type=Path);a=p.parse_args()
    b=a.data.read_bytes();assert hashlib.sha256(b).hexdigest()==DATA_SHA;data=json.loads(b);rows=[json.loads(x) for p in (a.qwen,a.mdlm) for x in p.read_text().splitlines()];m=audit(rows,data)
    rejected=0
    for c in ("missing","gold","prompt","choice","score","cache"):
        copyrows=copy.deepcopy(rows)
        if c=="missing":copyrows.pop()
        elif c=="gold":copyrows[0]["gold"]=["Z"]
        elif c=="prompt":copyrows[0]["prompt_sha256"]="bad"
        elif c=="choice":copyrows[0]["choice"]="Z"
        elif c=="score":copyrows[0]["correct"]=not copyrows[0]["correct"]
        else:copyrows[0]["cache_n"]=1
        try:audit(copyrows,data)
        except AssertionError:rejected+=1
        else:raise AssertionError(c)
    m["corruptions_rejected"]=rejected;print(json.dumps(m,indent=2))
if __name__=="__main__":main()
