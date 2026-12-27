"""Bounded C* parser and interpreter; source text is never executed."""
import argparse
import collections
import hashlib
import json
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "runs/X360-heldout-001"
ID = re.compile(r"[A-Za-z][A-Za-z0-9]*")
OPS = {"+Int": "+", "-Int": "-", "*Int": "*", "/Int": "/", "%Int": "%",
       "<Int": "<", "<=Int": "<=", ">Int": ">", ">=Int": ">=", "==Int": "==", "=/=Int": "!="}
PREC = {"||": 1, "&&": 1, "==": 2, "!=": 2, "<": 2, "<=": 2, ">": 2, ">=": 2,
        "+": 3, "-": 3, "*": 4, "/": 4, "%": 4}
KEYWORDS = {"int", "if", "else", "while", "halt", "break", "continue", "true", "false"}
PUNCT = {"(", ")", "{", "}", ";"}
LIMIT = 10**12

class Abstain(Exception):
    pass

def require(ok, why):
    if not ok:
        raise Abstain(why)

def extract(spec):
    require(isinstance(spec, str) and len(spec)<20000, "spec_size")
    table = {}
    def bind(token, meaning, allow_same=False):
        require(token not in PUNCT and token not in ("true","false"), "reserved_token")
        require(token not in table or (allow_same and table[token]==meaning), "conflict")
        table[token] = meaning
    def unique(pattern):
        hits = re.findall(pattern, spec)
        require(len(hits)==1, "missing_or_duplicate_rule")
        return hits[0]
    pairs = re.findall(r"<k> I1 (\S+) I2 => I1 (\S+Int) I2 \.\.\. </k>",spec)
    require(len(pairs)==len(OPS) and {op for _,op in pairs}==set(OPS), "integer_rules")
    for token, op in pairs:
        bind(token, OPS[op])
    unary = re.findall(r"<k> (\S+) I1 => 0 ([+-]Int) I1 \.\.\. </k>", spec)
    require(len(unary)==2 and {op for _,op in unary}=={"+Int","-Int"}, "unary_rules")
    for token, op in unary:
        require(table.get(token)==OPS[op], "unary_mapping")
    pairs = re.findall(r"<k> B1 (\S+) B2 => B1 (andBool|orBool) B2 \.\.\. </k>",spec)
    require(len(pairs)==2 and {op for _,op in pairs}=={"andBool","orBool"}, "boolean_rules")
    for token,op in pairs: bind(token, {"andBool":"&&","orBool":"||"}[op])
    bind(unique(r"<k> (\S+) B1 => notBool B1 \.\.\. </k>"), "!")
    bind(unique(r"<k> X (\S+) I:Int; => \. \.\.\.</k>"), "=")
    a,b=unique(r"<k> (\S+) \(true\)\s+S (\S+) _ ; => S \.\.\. </k>")
    require(unique(r"<k> (\S+) \(false\)\s+_ (\S+) S ; => S \.\.\. </k>")==(a,b),"if_rules")
    bind(a,"if");bind(b,"else")
    bind(unique(r'<k> \((\S+) \(B\) S ;\) => push\(R\)'),"while")
    bind(unique(r"<k> (\S+); ~> _ => \.</k>"),"halt")
    bind(unique(r"<k> (\S+); ~> S:ContMark => \. \.\.\.</k>"),"continue")
    bind(unique(r"<k> (\S+); ~> breakMarker => \. \.\.\.\s*</k>"),"break")
    bind(unique(r"<k> (\S+) X; => \. \.\.\. </k>"),"int")
    require(set(table.values())==set(PREC)|{"!","="}|(KEYWORDS-{"true","false"}),"mapping_coverage")
    # Verify declared grammar operator groups match the explicit meanings.
    grammar=spec.split("endmodule",1)[0]
    arithmetic=grammar[grammar.index("syntax AExp"):grammar.index("syntax PAExp")]
    binary=[table.get(t) for t in re.findall(r'AExp\s+"([^"]+)"\s+AExp',arithmetic)]
    require(len(binary)==5 and set(binary[:3])=={"*","/","%"} and set(binary[3:])=={"+","-"},"grammar_precedence")
    bexp=grammar[grammar.index("syntax BExp"):grammar.index("syntax PBExp")]
    relations=[table.get(t) for t in re.findall(r'AExp\s+"([^"]+)"\s+AExp',bexp)]
    logs=[table.get(t) for t in re.findall(r'BExp\s+"([^"]+)"\s+BExp',bexp)]
    require(set(relations)=={"<","<=",">",">=","==","!="} and len(relations)==6 and set(logs)=={"&&","||"} and len(logs)==2,"grammar_boolean")
    return table

def lex(code,table):
    require(isinstance(code,str) and len(code)<=16000,"program_size")
    symbols=sorted((set(table)|PUNCT)-{k for k in table if ID.fullmatch(k)},key=lambda s:(-len(s),s))
    pats=re.compile(r"\s+|[A-Za-z][A-Za-z0-9]*|[0-9]+|"+"|".join(re.escape(s) for s in symbols))
    i=0; tokens=[]
    while i<len(code):
        m=pats.match(code,i)
        require(bool(m),"unknown_token")
        t=m.group();i=m.end()
        if not t.isspace(): tokens.append(table.get(t,t))
        require(len(tokens)<=2048,"token_limit")
    return tokens

class Parser:
    def __init__(self,tokens):self.t=tokens;self.i=0
    def peek(self):return self.t[self.i] if self.i<len(self.t) else None
    def pop(self):
        t=self.peek();require(t is not None,"unexpected_eof");self.i+=1;return t
    def eat(self,t):require(self.pop()==t,"syntax")
    def name(self):
        t=self.pop();require(ID.fullmatch(t) and t not in KEYWORDS,"identifier");return t
    def expr(self,minimum=1,depth=0):
        require(depth<=64,"depth")
        t=self.pop()
        if t=="(":
            x=self.expr(depth=depth+1);self.eat(")")
        elif t in {"+","-","!"}:x=("un",t,self.expr(5,depth+1))
        elif t in {"true","false"}:x=("val",t=="true")
        elif t.isascii() and t.isdigit():
            require(len(t)<=13 and int(t)<=LIMIT,"integer_limit");x=("val",int(t))
        else:
            require(ID.fullmatch(t) and t not in KEYWORDS,"expression");x=("name",t)
        while self.peek() in PREC and PREC[self.peek()]>=minimum:
            t=self.pop();x=("bin",t,x,self.expr(PREC[t]+1,depth+1))
        return x
    def seq(self,end=None,depth=0):
        require(depth<=64,"depth")
        out=[]
        while self.peek()!=end:
            require(self.peek() is not None,"unexpected_eof")
            t=self.peek()
            if t=="int":
                self.pop();node=("decl",self.name())
            elif t in {"if","while"}:
                self.pop();self.eat("(");cond=self.expr();self.eat(")")
                self.eat("{");body=self.seq("}",depth+1);self.eat("}")
                if t=="if":
                    self.eat("else");self.eat("{");other=self.seq("}",depth+1);self.eat("}")
                    node=("if",cond,body,other)
                else:node=("while",cond,body)
            elif t in {"halt","continue","break"}:node=(self.pop(),)
            else:
                name=self.name();self.eat("=");node=("set",name,self.expr())
            self.eat(";");out.append(node)
        return out

def bounded(x):
    require(type(x) is int and abs(x)<=LIMIT,"integer_limit")
    return x

class Runtime:
    def __init__(self):self.store={};self.steps=0
    def tick(self):
        self.steps+=1;require(self.steps<=50_000,"step_limit")
    def expr(self,x):
        self.tick();k=x[0]
        if k=="val":return x[1]
        if k=="name":
            require(x[1] in self.store,"undeclared");return self.store[x[1]]
        if k=="un":
            op,v=x[1],self.expr(x[2])
            if op=="!":require(type(v) is bool,"boolean_type");return not v
            require(type(v) is int,"integer_type");return bounded(v if op=="+" else -v)
        op=x[1];a,b=self.expr(x[2]),self.expr(x[3])
        if op in {"&&","||"}:
            require(type(a) is bool and type(b) is bool,"boolean_type")
            return a and b if op=="&&" else a or b
        require(type(a) is int and type(b) is int,"integer_type")
        if op=="+":return bounded(a+b)
        if op=="-":return bounded(a-b)
        if op=="*":return bounded(a*b)
        if op in {"/","%"}:
            require(b!=0,"division_zero");q=(abs(a)//abs(b))*(-1 if (a<0)!=(b<0) else 1)
            return bounded(q if op=="/" else a-q*b)
        return {"<":a<b,"<=":a<=b,">":a>b,">=":a>=b,"==":a==b,"!=":a!=b}[op]
    def run(self,seq):
        for x in seq:
            self.tick();k=x[0]
            if k=="decl":require(x[1] not in self.store,"redeclaration");self.store[x[1]]=0
            elif k=="set":
                require(x[1] in self.store,"undeclared");self.store[x[1]]=bounded(self.expr(x[2]))
            elif k=="if":
                v=self.expr(x[1]);require(type(v) is bool,"condition_type")
                status=self.run(x[2] if v else x[3])
                if status:return status
            elif k=="while":
                while True:
                    self.tick();v=self.expr(x[1]);require(type(v) is bool,"condition_type")
                    if not v:break
                    status=self.run(x[2])
                    if status=="halt":return status
                    if status=="break":break
            else:return k
        return None

def execute(code,table):
    r=Runtime();start=time.process_time()
    try:
        parser=Parser(lex(code,table));seq=parser.seq()
        require(parser.i==len(parser.t),"trailing_tokens")
        status=r.run(seq);require(status in (None,"halt"),"unscoped_control")
        return {"store":r.store,"reason":"ok","steps":r.steps,"cpu_s":time.process_time()-start}
    except (Abstain,RecursionError) as e:
        return {"store":None,"reason":str(e) or "depth","steps":r.steps,"cpu_s":time.process_time()-start}

def ground(text):
    root=ET.fromstring(text)
    assert root.tag=="answer" and not root.attrib
    out={}
    for ch in root:
        assert ID.fullmatch(ch.tag) and ch.tag not in out and not ch.attrib and len(ch)==0
        out[ch.tag]=int(ch.text)
    return out

def digest(b):return hashlib.sha256(b).hexdigest()
def jwrite(p,v):p.write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
def data(source):
    import pandas as pd
    m=json.loads((DEST/"source-manifest.json").read_text());d={}
    for name,h in m["files"].items():
        p=source/name;assert digest(p.read_bytes())==h
        d[name]=pd.read_parquet(p).to_dict("records")
    return d

def score(source):
    ds=data(source);start=time.process_time()
    standard=ds["K_Standard.parquet"]
    assert len(standard)==162 and len(ds["K_NonStandard.parquet"])==324
    fixed=extract(standard[0]["semantics"])
    specs={}; rows=[]; source_audit=[]
    for kind in ("Standard","NonStandard"):
        k=ds["K_"+kind+".parquet"];s=ds["S_"+kind+".parquet"]
        s_index={(r["src-filename"],r["mutation-pattern"]):r for r in s}
        assert len(s_index)==len(s)==len(k)
        for row in k:
            pattern=row["mutation-pattern"];uid=row["src-filename"];sem=row["semantics"];h=digest(sem.encode())
            if h not in specs:
                t=time.process_time()
                specs[h]={"table":extract(sem),"cpu_s":time.process_time()-t}
            table=specs[h]["table"]
            # Prediction sees only changed program and supplied rule table.
            pred=execute(row["mutated-program"],table)
            base=execute(row["mutated-program"],fixed)
            # Source labels and original program only for evaluation/audit.
            gold=ground(row["ground-truth"]); peer=s_index[(uid,pattern)]
            same_gold=ground(peer["ground-truth"])==gold
            same_program=peer["mutated-program"]==row["mutated-program"]
            try:
                token_equal=lex(row["mutated-program"],table)==lex(row["program"],fixed)
            except Abstain:
                token_equal=False
            for z in (pred,base):z["correct"]=z["store"]==gold
            rows.append(dict(id=row["id"],file=uid,pattern=pattern,source_hash=digest(row["mutated-program"].encode()),spec_hash=h,gold=gold,adapted=pred,fixed=base))
            source_audit.append(dict(id=row["id"],same_gold=same_gold,same_program=same_program,token_equal=token_equal))
    result={}
    for pattern in ("Standard","KeywordSwap","KeywordObf"):
        group=[r for r in rows if r["pattern"]==pattern];assert len(group)==162
        result[pattern]={}
        for arm in ("adapted","fixed"):
            z=[r[arm] for r in group]
            result[pattern][arm]=dict(n=len(z),correct=sum(r["correct"] for r in z),emitted=sum(r["store"] is not None for r in z),wrong=sum(r["store"] is not None and not r["correct"] for r in z),cpu_s=sum(r["cpu_s"] for r in z),reasons=dict(collections.Counter(r["reason"] for r in z)))
    gates={"standard":result["Standard"]["fixed"]["correct"]>=120}
    for p in ("KeywordSwap","KeywordObf"):
        a,b=result[p]["adapted"],result[p]["fixed"]
        gates[p+"_coverage"]=a["correct"]>=120;gates[p+"_gain"]=a["correct"]-b["correct"]>=40
    gates["zero_wrong"]=all(v["adapted"]["wrong"]==0 for v in result.values())
    return rows,source_audit,dict(results=result,gates=gates,specs=specs,process_cpu_s=time.process_time()-start)

def strip(v):
    if isinstance(v,list):return [strip(x) for x in v]
    if isinstance(v,dict):return {k:strip(x) for k,x in v.items() if k not in ("cpu_s","process_cpu_s")}
    return v

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");a=p.parse_args()
    a.output.mkdir(exist_ok=True,parents=True)
    rows,au,rep=score(a.source)
    if a.audit:
        for n,v in (("rows",rows),("source-audit",au),("report",rep)):
            assert strip(json.loads((a.output/(n+".json")).read_text()))==strip(v)
        jwrite(a.output/"audit.json",dict(n=len(rows),same_gold=sum(r["same_gold"] for r in au),same_program=sum(r["same_program"] for r in au),aligned_tokens=sum(r["token_equal"] for r in au),replayed=True))
    else:
        for n,v in (("rows",rows),("source-audit",au),("report",rep)):jwrite(a.output/(n+".json"),v)
    print(json.dumps(rep,ensure_ascii=False))
if __name__=="__main__":main()
