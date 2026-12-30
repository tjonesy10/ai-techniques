"""Independent restricted source audit using Python AST as data, not execution."""
import ast
import json
import operator
import re
import sys
import zipfile
from fractions import Fraction
from pathlib import Path
from collections import Counter
from hashlib import sha256

FNS = {"add":operator.add,"subtract":operator.sub,"multiply":operator.mul,
       "divide":operator.truediv,"power":operator.pow}
CONSTANT_NAMES = {f"const_{n}":n for n in (1,2,3,4,6,10,100,1000,60,3600,180)}

def h(s):
    return sha256(s.encode() if isinstance(s,str) else s).hexdigest()

def digest(value):
    return h(json.dumps(value, sort_keys=True,separators=(",",":"),ensure_ascii=False))

def check(ok):
    if not ok: raise ValueError("audit mismatch")

def evaluate(node):
    if isinstance(node, ast.Constant) and type(node.value) is int and 0 <= node.value <= 999999:
        return ("lit",node.value), Fraction(node.value)
    if isinstance(node,ast.Name) and node.id in CONSTANT_NAMES:
        v=CONSTANT_NAMES[node.id];return ("const",v),Fraction(v)
    if not (isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in FNS
            and len(node.args)==2 and not node.keywords):
        raise ValueError("unsupported expression")
    op=node.func.id
    (a,x),(b,y)=map(evaluate,node.args)
    if op=="power" and not (y.denominator==1 and 0<=y<=8 and abs(x)<=10**6):
        raise ValueError("power")
    v=FNS[op](x,int(y) if op=="power" else y)
    if v.numerator.bit_length()>120 or v.denominator.bit_length()>120:raise ValueError("bound")
    return (op,*sorted((a,b),key=repr)) if op in ("add","multiply") else (op,a,b), v

def rebuild(row):
    nums=[int(m[0]) for m in re.finditer(r"\d+",row["Problem"])]
    steps=row["linear_formula"].lower().strip().rstrip("|").strip().split("|")
    values=[]; used=[]; deps=[]
    check(1<=len(steps)<=16)
    for i,line in enumerate(steps):
        # Substitute exact leaf addresses into a separately parsed expression.
        code=line.strip(); addresses=set(); reads=set()
        check(re.fullmatch(r"[a-z_]+\(\s*(?:n\d+|#\d+|const_\d+)\s*,\s*(?:n\d+|#\d+|const_\d+)\s*\)",code) is not None)
        def resolve(m):
            typ,k=m[1],int(m[2])
            if typ=="n":
                check(k<len(nums));addresses.add(k);return str(nums[k])
            check(k<i);addresses.update(used[k]);reads.update(deps[k]);reads.add(k)
            return values[k][0]
        code=re.sub(r"(?<![a-z_0-9])([n#])(\d+)\b",resolve,code)
        tree,v=evaluate(ast.parse(code,mode="eval").body)
        values.append((code,tree,v));used.append(addresses);deps.append(reads)
    check(used[-1] and deps[-1]==set(range(len(steps)-1)))
    _,tree,v=values[-1]
    return tree,v,sorted(used[-1]),len(steps)

def answer(row):
    opts=row["options"]
    s=" , ".join(opts) if isinstance(opts,list) else opts
    parts=re.split(r"(?<!\w)([a-e])\s*\)",s.lower())
    if len(parts)!=11 or parts[1::2]!=list("abcde"):return None
    try:
        raw=dict(zip(parts[1::2],parts[2::2]))[row["correct"].lower().strip()].strip(" ,")
    except KeyError:return None
    m=re.fullmatch(r"(-?\s*\d+(?:\s*\.\s*\d+)?)\s*(?:[a-z]+)?",raw)
    return str(Fraction("".join(m[1].split()))) if m else None

def expected(row):
    try: tree,v,refs,steps=rebuild(row)
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, RecursionError):
        return dict(linear=None,dual=None,references=[],steps=0,answer=answer(row))
    try:
        other,_=evaluate(ast.parse(row["annotated_formula"].lower().strip(),mode="eval").body)
        agrees=other==tree
    except (ValueError,SyntaxError,ZeroDivisionError,OverflowError,RecursionError):
        agrees=False
    return dict(linear=str(v), dual=str(v) if agrees else None, references=refs,steps=steps,
                answer=answer(row),tree_sha256=digest(tree))

def verify(receipt,row,manifest):
    check(receipt["row"]==manifest["row"])
    check(h(row["Problem"])==manifest["question_sha256"]==receipt["question_sha256"])
    check(receipt["template"]==manifest["masked_template_sha256"])
    check(receipt["revision"]==digest([row["Problem"],row["linear_formula"],row["annotated_formula"]]))
    exp=expected(row)
    for k,v in exp.items():check(receipt.get(k)==v)

def audit(source, path, manifest_path):
    raw=source.read_bytes()
    check(h(raw)=="7344f30456a7aef3176d4866cc953b35b41bec44eda6b00cdbcfde2876b2f07a")
    rows=json.loads(zipfile.ZipFile(source).read("test.json"))
    ms={m["row"]:m for m in json.loads(manifest_path.read_text())["test_manifest"]}
    rs=[json.loads(s) for s in path.read_text().splitlines()]
    check(len(rs)==len(ms)==256 and {r["row"] for r in rs}==set(ms))
    n=0; groups=Counter()
    for r in rs:
        row=rows[r["row"]]; m=ms[r["row"]]
        verify(r,row,m)
        for k,v in (("revision","0"*64),("question_sha256","0"*64),("linear","123456789"),("dual","123456789"),
                    ("references",r["references"]+[999]),("steps",r["steps"]+1)):
            bad=dict(r);bad[k]=v
            try:verify(bad,row,m)
            except ValueError:n+=1
            else:raise ValueError("accepted altered "+k)
        groups["verified"]+=1
    return {"verified":groups["verified"],"mutations_rejected":n}

if __name__=="__main__":
    print(json.dumps(audit(*map(Path,sys.argv[1:])),sort_keys=True))
