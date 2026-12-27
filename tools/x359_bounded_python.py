"""A bounded data-only AST interpreter. Never compile/eval/exec supplied code."""
import ast,itertools,math,operator
class Unsupported(ValueError):pass
class Returned(Exception):
    def __init__(self,value):self.value=value
MAX_NODES=128;MAX_ITEMS=128;MAX_STR=1024;MAX_INT=10**6;MAX_STEPS=1024
PRIMITIVES=(type(None),bool,int,float,str,list,tuple,dict,set)
BUILTINS={"len","range","list","tuple","str","int","bool","dict","set","abs","sum","min","max","sorted","enumerate","reversed","zip"}
METHODS={
 str:{"join","replace","split","rsplit","count","lower","upper","index","find","rfind","rindex","startswith","endswith","isdigit","islower","isupper","isnumeric","isascii","removeprefix","removesuffix","strip","lstrip","rstrip","partition","rpartition","capitalize","title","swapcase","casefold","isalnum","isalpha","isspace","zfill","center","ljust","rjust","expandtabs","splitlines"},
 list:{"append","pop","count","index","insert","copy","reverse","clear","sort","remove","extend"},
 tuple:{"count","index"},
 dict:{"items","keys","values","pop","copy","clear","get","popitem","update","setdefault"},
 set:{"add","discard","remove","clear","copy","union","intersection","difference","symmetric_difference","issubset","issuperset","isdisjoint","update"},
}
METHOD_NAMES=set.union(*METHODS.values())
BIN={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.FloorDiv:operator.floordiv,ast.Mod:operator.mod,ast.Pow:operator.pow,ast.BitAnd:operator.and_,ast.BitOr:operator.or_,ast.BitXor:operator.xor,ast.LShift:operator.lshift,ast.RShift:operator.rshift}
COMPARE={ast.Eq:operator.eq,ast.NotEq:operator.ne,ast.Lt:operator.lt,ast.LtE:operator.le,ast.Gt:operator.gt,ast.GtE:operator.ge,ast.In:lambda a,b:a in b,ast.NotIn:lambda a,b:a not in b,ast.Is:operator.is_,ast.IsNot:operator.is_not}
UN={ast.UAdd:operator.pos,ast.USub:operator.neg,ast.Not:operator.not_,ast.Invert:operator.invert}
ALLOWED={ast.Module,ast.FunctionDef,ast.arguments,ast.arg,ast.Assign,ast.AugAssign,ast.Return,ast.If,ast.For,ast.Expr,ast.Pass,ast.Name,ast.Constant,ast.List,ast.Tuple,ast.Dict,ast.Set,ast.BinOp,ast.UnaryOp,ast.BoolOp,ast.Compare,ast.Subscript,ast.Slice,ast.IfExp,ast.Call,ast.Attribute,ast.keyword,ast.Load,ast.Store,ast.And,ast.Or,*BIN,*COMPARE,*UN}
def require(cond):
    if not cond:raise Unsupported("outside bounded grammar")
def safe(x,depth=0,budget=None):
    if budget is None:budget=[4096]
    budget[0]-=1
    require(budget[0]>=0 and depth<=12 and type(x) in PRIMITIVES)
    if type(x)==int:require(abs(x)<=MAX_INT)
    if type(x)==float:require(math.isfinite(x) and abs(x)<=MAX_INT)
    if type(x)==str:require(len(x)<=MAX_STR)
    elif type(x) in (list,tuple,set,dict):
        require(len(x)<=MAX_ITEMS)
        for v in x:safe(v,depth+1,budget)
        if type(x)==dict:
            for v in x.values():safe(v,depth+1,budget)
    return x
def strict_eq(a,b):
    if type(a)!=type(b):return False
    if type(a) in (list,tuple):return len(a)==len(b) and all(strict_eq(x,y) for x,y in zip(a,b))
    if type(a)==dict:return len(a)==len(b) and all(any(strict_eq(k,j) and strict_eq(v,w) for j,w in b.items()) for k,v in a.items())
    if type(a)==set:return len(a)==len(b) and all(any(strict_eq(x,y) for y in b) for x in a)
    return a==b
def literal(s):
    require(len(s)<=2048);tree=ast.parse(s,mode="eval");require(sum(1 for _ in ast.walk(tree))<=MAX_NODES)
    return safe(ast.literal_eval(tree))
def inputs(s):
    require(len(s)<=2048);tree=ast.parse("f("+s+")",mode="eval");require(type(tree.body)==ast.Call and type(tree.body.func)==ast.Name and tree.body.func.id=="f" and not tree.body.keywords and sum(1 for _ in ast.walk(tree))<=MAX_NODES)
    return [safe(ast.literal_eval(v)) for v in tree.body.args]
def target_ok(t):
    return type(t)==ast.Name or (type(t) in (ast.Tuple,ast.List) and all(target_ok(x) for x in t.elts))
def parse(code):
    require(len(code)<=2048);tree=ast.parse(code);nodes=list(ast.walk(tree));require(len(nodes)<=MAX_NODES and all(type(n) in ALLOWED for n in nodes))
    require(len(tree.body)==1 and type(tree.body[0])==ast.FunctionDef)
    f=tree.body[0];a=f.args
    require(f.name=="f" and not f.decorator_list and f.returns is None and not getattr(f,"type_params",[]) and not a.posonlyargs and not a.kwonlyargs and not a.vararg and not a.kwarg and not a.defaults and not a.kw_defaults and all(v.annotation is None and not v.arg.startswith("__") for v in a.args))
    parents={id(ch):n for n in nodes for ch in ast.iter_child_nodes(n)}
    for n in nodes:
        if type(n)==ast.Name:require(not n.id.startswith("__"))
        if type(n)==ast.Assign:require(all(target_ok(t) for t in n.targets))
        if type(n)==ast.AugAssign:require(type(n.target)==ast.Name)
        if type(n)==ast.For:require(target_ok(n.target))
        if type(n)==ast.Attribute:require(n.attr in METHOD_NAMES and type(parents[id(n)])==ast.Call and parents[id(n)].func is n)
        if type(n)==ast.Call:
            require((type(n.func)==ast.Name and n.func.id in BUILTINS) or (type(n.func)==ast.Attribute and n.func.attr in METHOD_NAMES))
            require(all(k.arg is not None and not k.arg.startswith("__") for k in n.keywords))
    return f
def admission(code):
    try:parse(code);return True
    except (Unsupported,SyntaxError,ValueError,TypeError,RecursionError):return False
def checked_binary(op,a,b,inplace=False):
    if op==ast.Pow:require(type(b) in (int,float) and abs(b)<=10)
    if op in (ast.LShift,ast.RShift):require(type(b)==int and 0<=b<=32)
    if op==ast.Mult:
        if type(a) in (str,list,tuple) and type(b) is int:require(len(a)*max(0,b)<=(MAX_STR if type(a)==str else MAX_ITEMS))
        if type(b) in (str,list,tuple) and type(a) is int:require(len(b)*max(0,a)<=(MAX_STR if type(b)==str else MAX_ITEMS))
    if op==ast.Mod:require(type(a) in (int,float,bool)) # avoid unbounded string format widths
    fn=({ast.Add:operator.iadd,ast.Mult:operator.imul,ast.BitOr:operator.ior,ast.BitAnd:operator.iand,ast.BitXor:operator.ixor}.get(op,BIN[op]) if inplace else BIN[op])
    return safe(fn(a,b))
def sequence(v):
    require(type(v) in (list,tuple,str,dict,set));require(len(v)<=MAX_ITEMS);return list(v)
class Machine:
    def __init__(self):self.env={};self.steps=0
    def tick(self):
        self.steps+=1;require(self.steps<=MAX_STEPS)
    def assign(self,t,v):
        self.tick();safe(v)
        if type(t)==ast.Name:self.env[t.id]=v
        else:
            z=sequence(v);require(len(z)==len(t.elts))
            for a,b in zip(t.elts,z):self.assign(a,b)
    def expr(self,n):
        self.tick();t=type(n)
        if t==ast.Constant:return safe(n.value)
        if t==ast.Name:return self.env[n.id]
        if t in (ast.List,ast.Tuple,ast.Set):return safe({ast.List:list,ast.Tuple:tuple,ast.Set:set}[t](self.expr(x) for x in n.elts))
        if t==ast.Dict:
            require(all(k is not None for k in n.keys));return safe({self.expr(k):self.expr(v) for k,v in zip(n.keys,n.values)})
        if t==ast.BinOp:return checked_binary(type(n.op),self.expr(n.left),self.expr(n.right))
        if t==ast.UnaryOp:return safe(UN[type(n.op)](self.expr(n.operand)))
        if t==ast.BoolOp:
            for v in n.values:
                r=self.expr(v)
                if (type(n.op)==ast.And and not r) or (type(n.op)==ast.Or and r):break
            return r
        if t==ast.Compare:
            a=self.expr(n.left)
            for op,v in zip(n.ops,n.comparators):
                b=self.expr(v)
                # identity on mutable/number values is implementation-sensitive; only None/bool reliable
                if type(op) in (ast.Is,ast.IsNot):require(a is None or b is None or type(a)==bool or type(b)==bool)
                if not COMPARE[type(op)](a,b):return False
                a=b
            return True
        if t==ast.IfExp:return self.expr(n.body if self.expr(n.test) else n.orelse)
        if t==ast.Subscript:
            a=self.expr(n.value);sl=n.slice
            key=slice(*(self.expr(x) if x is not None else None for x in (sl.lower,sl.upper,sl.step))) if type(sl)==ast.Slice else self.expr(sl)
            return safe(a[key])
        if t==ast.Call:
            # Evaluate receiver first, then arguments, as Python does.
            fn=n.func;receiver=self.expr(fn.value) if type(fn)==ast.Attribute else None
            args=[self.expr(v) for v in n.args];kw={k.arg:self.expr(k.value) for k in n.keywords}
            if type(fn)==ast.Name:
                require(fn.id not in self.env);return self.builtin(fn.id,args,kw)
            require(type(receiver) in METHODS and fn.attr in METHODS[type(receiver)] and set(kw)<=({"reverse"} if type(receiver)==list and fn.attr=="sort" else set()))
            # Bound repeated string padding and expansion before executing primitive method.
            if type(receiver)==str and fn.attr in ("center","ljust","rjust","zfill","expandtabs") and args:require(type(args[0])==int and abs(args[0])<=MAX_STR)
            if type(receiver)==str and fn.attr=="join" and args:require(sum(len(x) for x in sequence(args[0]) if type(x)==str)+MAX_ITEMS*len(receiver)<=MAX_STR)
            result=getattr(receiver,fn.attr)(*args,**kw) # exact built-in type + fixed method, never arbitrary objects
            safe(receiver)
            if type(result) in (type({}.keys()),type({}.items()),type({}.values())):return safe(list(result))
            return safe(result)
        raise Unsupported("expression")
    def builtin(self,name,args,kw):
        require(set(kw)<=({"reverse"} if name=="sorted" else set()))
        if name=="range":
            r=range(*args);require(len(r)<=MAX_ITEMS);return safe(list(r))
        if name=="enumerate":require(len(args) in (1,2));return safe(list(enumerate(sequence(args[0]),*args[1:])))
        if name=="reversed":require(len(args)==1);return safe(list(reversed(sequence(args[0]))))
        if name=="zip":return safe(list(zip(*(sequence(x) for x in args))))
        fn={"len":len,"list":list,"tuple":tuple,"str":str,"int":int,"bool":bool,"dict":dict,"set":set,"abs":abs,"sum":sum,"min":min,"max":max,"sorted":sorted}[name]
        return safe(fn(*args,**kw))
    def block(self,stmts):
        for n in stmts:
            self.tick();t=type(n)
            if t==ast.Assign:
                v=self.expr(n.value)
                for a in n.targets:self.assign(a,v)
            elif t==ast.AugAssign:
                v=checked_binary(type(n.op),self.env[n.target.id],self.expr(n.value),True);self.assign(n.target,v)
            elif t==ast.Return:raise Returned(self.expr(n.value) if n.value else None)
            elif t==ast.If:self.block(n.body if self.expr(n.test) else n.orelse)
            elif t==ast.For:
                z=self.expr(n.iter)
                require(type(z) in (tuple,str,list,dict,set) and len(z)<=MAX_ITEMS)
                for i,v in enumerate(z):
                    require(i<MAX_ITEMS);self.tick();self.assign(n.target,v);self.block(n.body)
                self.block(n.orelse)
            elif t==ast.Expr:self.expr(n.value)
            elif t==ast.Pass:pass
            else:raise Unsupported("statement")
def interpret(code,inp):
    try:
        f=parse(code);v=inputs(inp);require(len(v)==len(f.args.args));m=Machine();m.env=dict(zip((x.arg for x in f.args.args),v))
        try:m.block(f.body);return True,None,m.steps,"returned"
        except Returned as r:return True,safe(r.value),m.steps,"returned"
    except (Unsupported,SyntaxError,ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,OverflowError,RecursionError,AttributeError,RuntimeError) as e:return False,None,0,type(e).__name__
