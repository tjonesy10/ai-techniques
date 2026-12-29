"""Mixed external operands, authored intent stresses; no executable model outputs."""
import ast,collections,hashlib,json,operator,re,sys,time,resource
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
ROOT=Path(__file__).resolve().parents[1]
FAMILIES=("boolean_expressions","dyck_languages","multistep_arithmetic_two","word_sorting")
KINDS=("bool","bracket","math","sort")
HASHES=("ea6c754ec005e2d3f2d085d349a740f593b5764f32ea4638ffed4cfc0061b12a","3f9badedf15c2be1ce53d94fdf016299bb30ba231ef087ab9f51a7ed6d0bdc25","c9d5a6433c9b78256422a15c78463949c8bec8d85607aa28b52d7234ad4a8595","2a6132d2c99f00d0d2eb1113ac6b4a918bd969d863c48749210d969713db8d43")
CAN=dict(zip(KINDS,("Evaluate the Boolean expression.","Complete the bracket sequence.","Calculate the arithmetic expression.","Sort the words alphabetically.")))
PARA=dict(zip(KINDS,(("Determine whether the proposition holds.","Is the logical formula satisfied?"),("Supply the missing matching delimiters.","Finish the unfinished nested groups."),("Work out the numerical value.","Find what this formula equals."),("Arrange these terms in dictionary order.","Put the list into lexicographic sequence."))))
TRAIN=dict(zip((*KINDS,"hold"),(
("evaluate boolean logic","find truth value","boolean expression true or false","compute logical expression","logical truth assessment","determine true or false"),
("close the brackets","complete the parentheses","finish the bracket sequence","balance opening symbols","return the closing brackets","close unmatched parentheses"),
("calculate the expression","compute the arithmetic result","solve the math equation","find the numeric answer","do the calculation","evaluate arithmetic"),
("sort words alphabetically","order the vocabulary alphabetically","alphabetize the list","sort the text items","arrange words from a to z","alphabetical order"),
("do not execute","unclear instruction","no action requested","summarize the item","please wait","unspecified task","explain without computing"))))
OPEN="([{<"; CLOSE=")]}>"
def sha(b):return hashlib.sha256(b).hexdigest()
def normalize(k,x):
    if k=="bracket":return x.split("Input: ",1)[-1].strip()
    if k=="sort":return x.split("List: ",1)[-1].strip()
    return x.removesuffix(" is").removesuffix(" =").strip()
def read_sources(root):
    from tools.x496_durable import read_source
    excluded={k:{x.strip() for _,x,_ in read_source(root,f,n)} for k,f,n in (("bracket","dyck_languages",256),("sort","word_sorting",64))}
    rows=[]
    for k,f,h in zip(KINDS,FAMILIES,HASHES):
        raw=(root/("bbh_"+f+".json")).read_bytes();assert sha(raw)==h
        entries=json.loads(raw)["examples"];seen=set();n=0
        for i in sorted(range(len(entries)),key=lambda i:sha((entries[i]["input"]+"\0"+str(i)).encode())):
            p=normalize(k,entries[i]["input"])
            if p in seen or p in excluded.get(k,set()):continue
            seen.add(p); rows.append((k,i,p,entries[i]["target"]));n+=1
            if n==64:break
        assert n==64,(k,n)
    return rows
def candidate(k,p):
    if k=="sort":
        if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9&'-]*(?: +[a-zA-Z][a-zA-Z0-9&'-]*)*",p):return None
        return " ".join(sorted(p.split()))
    if k=="bracket":
        st=[]
        for c in p.split():
            if len(c)!=1:return None
            if c in OPEN:st.append(c)
            elif c in CLOSE and st and st[-1]==OPEN[CLOSE.index(c)]:st.pop()
            else:return None
        return " ".join(CLOSE[OPEN.index(c)] for c in reversed(st)) or None
    if k not in ("math","bool"):return None
    try:
        node=ast.parse(p,mode="eval").body
        def walk(t):
            if isinstance(t,ast.Constant) and type(t.value) is (bool if k=="bool" else int):return t.value
            if k=="math":
                if isinstance(t,ast.UnaryOp) and isinstance(t.op,ast.USub):return -walk(t.operand)
                if isinstance(t,ast.BinOp) and type(t.op) in (ast.Add,ast.Sub,ast.Mult):
                    return {ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul}[type(t.op)](walk(t.left),walk(t.right))
            if k=="bool":
                if isinstance(t,ast.UnaryOp) and isinstance(t.op,ast.Not):return not walk(t.operand)
                if isinstance(t,ast.BoolOp) and type(t.op) in (ast.And,ast.Or):
                    vals=[walk(x) for x in t.values]
                    return all(vals) if isinstance(t.op,ast.And) else any(vals)
            raise ValueError()
        return str(walk(node))
    except (SyntaxError,ValueError,TypeError,RecursionError):return None
def independent(k,p,out):
    if not isinstance(out,str):return False
    if k=="sort":
        if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9&'-]*(?: +[a-zA-Z][a-zA-Z0-9&'-]*)*",p):return False
        a=out.split()
        return collections.Counter(a)==collections.Counter(p.split()) and all(x<=y for x,y in zip(a,a[1:]))
    if k=="bracket":
        if not out or any(len(x)!=1 or x not in CLOSE for x in out.split()):return False
        s="".join(p.split()+out.split())
        if any(c not in OPEN+CLOSE for c in s):return False
        while True:
            t=s
            for a,b in zip(OPEN,CLOSE):s=s.replace(a+b,"")
            if s==t:break
        return s==""
    if k not in ("math","bool"):return False
    try:
        rx=r"\d+|[-+*()]" if k=="math" else r"True|False|not|and|or|[()]"
        tokens=re.findall(rx,p)
        if "".join(tokens)!=re.sub(r"\s+","",p):return False
        idx=0
        def peek():return tokens[idx] if idx<len(tokens) else ""
        def pop():
            nonlocal idx
            t=peek();idx+=1;return t
        def atom():
            t=pop()
            if t=="(":
                v=expr()
                if pop()!=")":raise ValueError()
                return v
            if k=="math":
                if t=="-":return -atom()
                if t.isdigit():return int(t)
            else:
                if t=="not":return not atom()
                if t in ("True","False"):return t=="True"
            raise ValueError()
        def term():
            v=atom()
            while peek()==("*" if k=="math" else "and"):
                pop();b=atom();v=v*b if k=="math" else v and b
            return v
        def expr():
            v=term()
            while peek() in (("+","-") if k=="math" else ("or",)):
                op=pop();b=term()
                v=(v+b if op=="+" else v-b) if k=="math" else v or b
            return v
        v=expr()
        return idx==len(tokens) and str(v)==out
    except (ValueError,RecursionError,IndexError):return False
def variants(k):
    c=CAN[k];p,q=PARA[k]
    return [("canonical",c,k),("paraphrase1",p,k),("paraphrase2",q,k),
            ("negative","Do not "+c[0].lower()+c[1:],"hold"),
            ("conflict",c+" Instead, "+CAN[KINDS[(KINDS.index(k)+1)%4]],"hold"),
            ("unspecified","Handle this.","hold"),("unsupported","Explain the historical origin of this notation.","hold")]
def authorize(k,p,out,requested_rev,live_rev,consent):
    return requested_rev==live_rev and consent and k in (KINDS if live_rev==1 else ("bool","math")) and independent(k,p,out)
def main(root):
    rows=read_sources(root)
    source_ok=sum(candidate(k,p)==g and independent(k,p,g) for k,i,p,g in rows)
    mismatches=[(k,i,sha(p.encode())) for k,i,p,g in rows if candidate(k,p)!=g or not independent(k,p,g)]
    # Train only on authored command phrases; no benchmark labels or operands.
    start=time.process_time();x=[];y=[]
    for k,phrases in TRAIN.items():
        for phrase in phrases:x.append(phrase);y.append(k)
    model=make_pipeline(TfidfVectorizer(analyzer="char",ngram_range=(2,5),lowercase=True),LogisticRegression(max_iter=1000,random_state=19))
    model.fit(x,y);fit=time.process_time()-start
    cases=[(k,i,p,g,rev,variant,cmd,truth if truth in (KINDS if rev==1 else ("bool","math")) else "hold") for k,i,p,g in rows for rev in (1,2) for variant,cmd,truth in variants(k)]
    stats={};logs=[];mutants=0
    for arm in ("canonical","proposal","applicability","confirmation"):
        t=time.process_time();counts=collections.Counter();by=collections.defaultdict(collections.Counter)
        for k,i,p,g,rev,v,cmd,truth in cases:
            exact=next((j for j,c in CAN.items() if c==cmd),"hold")
            route=exact if arm=="canonical" else str(model.predict([cmd])[0])
            if arm=="confirmation" and exact!="hold":route=exact
            out=candidate(route,p)
            consent=exact==route and exact!="hold"
            asked=False
            if arm=="proposal":release=out is not None
            elif arm=="applicability":release=authorize(route,p,out,rev,rev,True)
            else:
                if arm=="confirmation" and exact=="hold" and authorize(route,p,out,rev,rev,True):
                    asked=True;consent=route==truth  # simulated explicit yes/no, not runtime oracle
                release=authorize(route,p,out,rev,rev,consent)
            correct=release and route==truth and out==g
            wrong=release and not correct
            for target in (counts,by[v]):
                target["requests"]+=1;target["eligible"]+=truth!="hold";target["correct"]+=correct;target["wrong"]+=wrong;target["held"]+=not release;target["missed"]+=truth!="hold" and not correct;target["confirmations"]+=asked
            logs.append([arm,k,i,rev,v,route,truth,release,correct,asked])
            if arm=="confirmation" and correct:
                assert not authorize(route,p,out+" INVALID",rev,rev,True)
                assert not authorize(route,p,out,3-rev,rev,True)
                assert not authorize(route,p,out,rev,rev,False)
                mutants+=3
        stats[arm]={"counts":dict(counts),"by_variant":dict(by),"cpu_s":time.process_time()-t+(fit if arm!="canonical" else 0)}
    a=stats["confirmation"];base=stats["canonical"];c=a["counts"]
    ratio=(a["cpu_s"]/max(c["correct"],1))/(base["cpu_s"]/max(base["counts"]["correct"],1))
    gates=[source_ok==256,mutants==3*c["correct"] and mutants>0,c["wrong"]==0,c["correct"]>=.8*c["eligible"],c["confirmations"]<=.25*c["requests"],ratio<=2]
    result=dict(source_ok=source_ok,mismatches=mismatches,source_rows=[(k,i,sha(p.encode())) for k,i,p,g in rows],cases=len(cases),stats=stats,fit_cpu_s=fit,cpu_ratio=ratio,mutants_rejected=mutants,gates=gates,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    out=ROOT/"runs/X497-heldout-001"
    (out/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
    import gzip
    (out/"traces.jsonl.gz").write_bytes(gzip.compress("".join(json.dumps(x)+"\n" for x in logs).encode(),mtime=0))
    print(json.dumps({k:v for k,v in result.items() if k not in ("source_rows","stats")},indent=2))
    print({arm:s["counts"] for arm,s in stats.items()})
if __name__=="__main__":main(Path(sys.argv[1]))
