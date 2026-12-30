"""Typed schema categories narrow offers but never grant authority."""
import math
from runtime import schema_advisory_worker as base

TYPES={'array','boolean','integer','null','number','object','string'}
KEYWORDS={'const','enum','required','type','uniqueItems'}

def equal(x,y):
    if type(x) in (int,float) and type(y) in (int,float):return x==y
    if type(x) is not type(y):return False
    if isinstance(x,list):return len(x)==len(y) and all(equal(a,b) for a,b in zip(x,y))
    if isinstance(x,dict):return x.keys()==y.keys() and all(equal(x[k],y[k]) for k in x)
    return x==y

def eligible_schema(s):
    if type(s) is not dict or len(s)!=1:return False
    k,b=next(iter(s.items()))
    if k=='const':return True
    if k=='enum':return type(b) is list and bool(b)
    if k=='required':return type(b) is list and all(type(x) is str for x in b) and len(set(b))==len(b)
    if k=='uniqueItems':return type(b) is bool
    if k=='type':
        a=[b] if type(b) is str else b
        return type(a) is list and bool(a) and all(type(x) is str and x in TYPES for x in a) and len(set(a))==len(a)
    return False

def finite_number(x):
    return type(x) is int or (type(x) is float and math.isfinite(x))

def has_type(s,x):
    if s=='number':return finite_number(x)
    if s=='integer':return finite_number(x) and (type(x) is int or x.is_integer())
    return type(x) is {'array':list,'boolean':bool,'null':type(None),'object':dict,'string':str}[s]

def valid(s,x):
    if not eligible_schema(s):raise ValueError('unsupported schema')
    k,b=next(iter(s.items()))
    if k=='const':return equal(x,b)
    if k=='enum':return any(equal(x,y) for y in b)
    if k=='required':return type(x) is not dict or all(key in x for key in b)
    if k=='uniqueItems':return not b or type(x) is not list or not any(equal(a,v) for i,a in enumerate(x) for v in x[:i])
    return any(has_type(t,x) for t in ([b] if type(b) is str else b))

def menu(groups,category):
    if type(category) is not str or category not in KEYWORDS:return []
    return sorted(g for g in groups if g.split(':',1)[0]==category)

def publish(path,task,revision,slot,schema,instance,key,crash=None):
    return base.publish(path,task,revision,slot,schema,instance,key,crash,validator=valid)
