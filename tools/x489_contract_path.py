"""Executable boundary test over independently authored PR-grounded typed histories."""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path
import sys
import resource
from copy import deepcopy

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / 'fixtures/x489'
def read(name):
    return json.loads((FIX / (name + '.json')).read_text())
def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
def replay(events, family, catalog):
    state = {}
    for i, event in enumerate(events, 1):
        if set(event) != {'seq','scope','source','changes'} or event['seq'] != i or event['scope'] != family or event['source'] != catalog['head'] or not isinstance(event['changes'], list):
            raise ValueError('bad event envelope')
        seen = set()
        for change in event['changes']:
            if set(change) != {'key','before','after'}:
                raise ValueError('bad change envelope')
            key, before, after = (change[k] for k in ('key','before','after'))
            if key in seen or key not in catalog['options'] or after not in catalog['options'][key] or before != state.get(key):
                raise ValueError('invalid key, choice or prior')
            seen.add(key)
            state[key] = after
    if set(state) != set(catalog['options']):
        raise ValueError('incomplete contract')
    return state

def bad_events(events):
    for mode in ['scope','source','seq','key','before','schema']:
        mutated = deepcopy(events)
        event = mutated[0]
        if mode == 'scope': event['scope'] = 'other'
        if mode == 'source': event['source'] = '0'*40
        if mode == 'seq': event['seq'] = 2
        if mode == 'key': event['changes'][0]['key'] = '__unknown__'
        if mode == 'before': event['changes'][0]['before'] = '__incorrect_prior__'
        if mode == 'schema': event['changes'][0]['extra'] = 1
        yield mode, mutated

def expression(node, arg, value):
    if isinstance(node, ast.Name) and node.id == arg:
        return value
    if isinstance(node, ast.Constant) and type(node.value) in (int,float):
        return node.value
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'float' and len(node.args) == 1 and not node.keywords:
        return float(expression(node.args[0],arg,value))
    if isinstance(node, ast.BinOp) and isinstance(node.op,(ast.Sub,ast.Div)):
        left,right = (expression(x,arg,value) for x in (node.left,node.right))
        return left-right if isinstance(node.op,ast.Sub) else left/right
    if isinstance(node,ast.Compare) and len(node.ops)==len(node.comparators)==1:
        l,r=expression(node.left,arg,value),expression(node.comparators[0],arg,value)
        op=node.ops[0]
        if isinstance(op,ast.Lt): return l<r
        if isinstance(op,ast.Gt): return l>r
        if isinstance(op,ast.LtE): return l<=r
        if isinstance(op,ast.GtE): return l>=r
    if isinstance(node,ast.BoolOp) and isinstance(node.op,(ast.And,ast.Or)):
        vals=[expression(x,arg,value) for x in node.values]
        if all(type(x) is bool for x in vals):
            return all(vals) if isinstance(node.op,ast.And) else any(vals)
    raise ValueError('unsupported expression: '+type(node).__name__)

def functions(raw, sha):
    if hashlib.sha256(raw).hexdigest()!=sha: raise ValueError('source digest mismatch')
    tree=ast.parse(raw)
    found={}
    for node in tree.body:
        if isinstance(node,ast.FunctionDef) and node.name in ('normalize_dow','normalize_hod'):
            if node.decorator_list or len(node.args.args)!=1 or node.args.posonlyargs or node.args.kwonlyargs or node.args.vararg or node.args.kwarg or node.args.defaults:
                raise ValueError('unexpected args')
            b=node.body
            if isinstance(b[0],ast.Expr) and isinstance(b[0].value,ast.Constant) and isinstance(b[0].value.value,str): b=b[1:]
            if len(b)!=2 or not isinstance(b[1],ast.Return): raise ValueError('unexpected body')
            guard=b[0]
            if isinstance(guard,ast.Assert):
                if guard.msg is not None: raise ValueError('unsupported assertion message')
            elif isinstance(guard,ast.If):
                if guard.orelse or len(guard.body)!=1 or not isinstance(guard.body[0],ast.Raise): raise ValueError('unsupported guard')
                exc=guard.body[0].exc
                if not isinstance(exc,ast.Call) or not isinstance(exc.func,ast.Name) or exc.func.id!='ValueError' or guard.body[0].cause is not None: raise ValueError('unsupported exception')
                # Deliberately never evaluate exception messages. Only permit a literal
                # or simple formatting of the bound argument, no side effects.
                if exc.keywords or len(exc.args)!=1: raise ValueError('unsupported exception arguments')
                msg=exc.args[0]
                if not isinstance(msg,ast.JoinedStr): raise ValueError('unsupported message')
                for item in msg.values:
                    if isinstance(item,ast.Constant) and isinstance(item.value,str): continue
                    if isinstance(item,ast.FormattedValue) and isinstance(item.value,ast.Name) and item.value.id==node.args.args[0].arg and item.conversion==-1 and item.format_spec is None: continue
                    raise ValueError('unsupported message interpolation')
            else: raise ValueError('unsupported statement')
            arg=node.args.args[0].arg
            # Validate complete expression trees before first decision.
            for val in (-1,1,100):
                if type(expression(guard.test,arg,val)) is not bool: raise ValueError('not boolean guard')
                if type(expression(b[1].value,arg,val)) not in (int,float): raise ValueError('non-numeric return')
            if node.name in found: raise ValueError('duplicate definition')
            found[node.name]=(arg,guard,b[1].value)
    if set(found)!={'normalize_dow','normalize_hod'}: raise ValueError('missing function')
    return found

def observe(fn, value, optimized):
    arg, guard, ret=fn
    holds=expression(guard.test,arg,value)
    if isinstance(guard,ast.Assert) and not optimized and not holds: return ['error','AssertionError']
    if isinstance(guard,ast.If) and holds: return ['error','ValueError']
    return ['value',expression(ret,arg,value)]

PIN={'base':'0d3c22490237838a7c46ffdb1b699cf20f384239fa73b7ac958a6f3abc5f9be7','head':'25733c6419cd8445639a5b96c57b46b408cb70b9a081a89f848d894d8303dd1a'}

def run(source_dir):
    cats={x['family']:x for x in read('sources')}
    rows=[]
    typed={x['id']:x['typed_events'] for x in read('events')}
    for case in read('histories'):
        cat=cats[case['family']];ev=typed[case['id']];latest={c['key']:c['after'] for c in ev[-1]['changes']}
        first={}
        for e in ev:
            for c in e['changes']: first.setdefault(c['key'],c['after'])
        checked=replay(ev,case['family'],cat)
        rejects=[]
        for mode,bad in bad_events(ev):
            try: replay(bad,case['family'],cat)
            except ValueError: rejects.append(mode)
        rows.append({'id':case['id'],'latest':latest,'first':first,'ledger':checked,'rejected':rejects})
    actual=[]; controls=[]
    for version,sha in PIN.items():
        raw=(source_dir/(version+'.py.txt')).read_bytes()
        fns=functions(raw,sha)
        try: functions(raw+b'\n',sha)
        except ValueError: controls.append(version+'-digest')
        for name,fn in sorted(fns.items()):
            for optimized in (False,True):
                for x in range(-32,56):actual.append([version,name,optimized,x,observe(fn,x,optimized)])
    # New code is a locally authored deliberately invalid AST; no source execution.
    illegal=b'def normalize_dow(dow):\n  assert dow >= 0\n  return danger(dow)\ndef normalize_hod(hod):\n  assert hod >= 0\n  return hod\n'
    try: functions(illegal,hashlib.sha256(illegal).hexdigest())
    except ValueError: controls.append('unsupported-ast')
    return {'contracts':rows,'actual':actual,'source_controls':controls}
if __name__=='__main__':
    result=run(Path(sys.argv[1]))
    print(json.dumps({'digest':digest(result),'rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'result':result},ensure_ascii=False,sort_keys=True))
