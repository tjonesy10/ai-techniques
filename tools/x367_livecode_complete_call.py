"""Format-only adapter for the frozen X359 data-only AST interpreter."""
from __future__ import annotations
import argparse
import ast
import collections
import hashlib
import json
import math
import time
from pathlib import Path
import pyarrow.parquet as pq
from tools.x359_bounded_python import admission, interpret, inputs, literal, strict_eq, Unsupported

ROOT = Path(__file__).resolve().parents[1]
MAN = ROOT / "runs/X367-heldout-001/source-manifest.json"
BASIC = frozenset(("int","float","str","bool","list","tuple","dict","set","None"))
TYPING = frozenset(("List","Tuple","Dict","Set","Optional","Union","Any","Sequence","Iterable","Mapping","Literal","FrozenSet"))
SAFE_NAMES = BASIC | TYPING
LITERAL_ERRORS = (ValueError, SyntaxError, TypeError, RecursionError, OverflowError, AttributeError)
def digest(data):
    if isinstance(data, str): data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()
def serialize(x):
    return json.dumps(x,sort_keys=True,indent=2)+"\n"
def check(cond, reason):
    if not cond: raise Unsupported(reason)
def nodes(t):
    return sum(1 for _ in ast.walk(t))
def ann_ok(t):
    if t is None: return True
    if type(t) is ast.Name: return t.id in SAFE_NAMES
    if type(t) is ast.Constant: return t.value is None
    if type(t) is ast.Subscript:
        return type(t.value) is ast.Name and t.value.id in SAFE_NAMES and ann_ok(t.slice)
    if type(t) is ast.Tuple: return all(ann_ok(e) for e in t.elts)
    return False
def normalize(code, argument_text, name):
    try:
        check(type(code) is str and type(argument_text) is str and len(code)<=2048 and len(argument_text)<=2048,"source_length")
        tree=ast.parse(code)
        check(nodes(tree)<=128,"source_nodes")
        check(tree.body and type(tree.body[-1]) is ast.FunctionDef,"top_level_shape")
        f=tree.body[-1];imported=set()
        for stmt in tree.body[:-1]:
            check(type(stmt) is ast.ImportFrom and stmt.module=="typing" and stmt.level==0,"top_level_import")
            check(all(x.name in TYPING and x.asname is None for x in stmt.names),"typing_import")
            imported.update(x.name for x in stmt.names)
        check(f.name==name and not f.decorator_list and not getattr(f,"type_params",[]) and f.type_comment is None,"definition")
        a=f.args
        check(not (a.posonlyargs or a.kwonlyargs or a.vararg or a.kwarg or a.defaults or a.kw_defaults),"signature")
        names=[x.arg for x in a.args]
        check(len(set(names))==len(names) and all(not x.startswith("__") for x in names),"parameter_names")
        check(all(x.type_comment is None and ann_ok(x.annotation) for x in a.args) and ann_ok(f.returns),"annotation")
        check(not any(type(n) is ast.Name and n.id in imported for st in f.body for n in ast.walk(st)),"typing_body_reference")
        initial=[ast.dump(s,include_attributes=False) for s in f.body]
        call=ast.parse(argument_text,mode="eval")
        check(type(call.body) is ast.Call and type(call.body.func) is ast.Name and call.body.func.id==name and nodes(call)<=128,"call_shape")
        check(not call.body.args,"positional_argument")
        keys=[k.arg for k in call.body.keywords]
        check(all(k is not None for k in keys) and len(keys)==len(set(keys)) and set(keys)==set(names),"keyword_binding")
        mapping={k.arg:k.value for k in call.body.keywords}
        expected=[literal(ast.unparse(mapping[n])) for n in names]
        norm_input=", ".join(ast.unparse(mapping[n]) for n in names)
        # Rewrite the signature only, never the instruction body.
        f.name="f";f.returns=None
        for x in a.args: x.annotation=None
        transformed=ast.Module(body=[f],type_ignores=[])
        norm_code=ast.unparse(transformed)
        again=ast.parse(norm_code).body[0]
        check(initial==[ast.dump(s,include_attributes=False) for s in again.body],"body_changed")
        check([x.arg for x in again.args.args]==names and strict_eq(inputs(norm_input),expected),"binding_changed")
        return norm_code,norm_input,"adapted"
    except Unsupported as e:
        return None,None,str(e)
    except LITERAL_ERRORS as e:
        return None,None,type(e).__name__
def independent_binding(original, argument_text, name, norm_code, norm_input):
    src=ast.parse(original)
    functions=[x for x in src.body if type(x) is ast.FunctionDef]
    assert len(functions)==1 and functions[0].name==name
    old=functions[0];new=ast.parse(norm_code).body
    assert len(new)==1 and type(new[0]) is ast.FunctionDef and new[0].name=="f"
    new=new[0]
    assert ast.dump(ast.Module(body=old.body,type_ignores=[]))==ast.dump(ast.Module(body=new.body,type_ignores=[]))
    assert all(x.annotation is None for x in new.args.args) and new.returns is None
    oldnames=tuple(x.arg for x in old.args.args);newnames=tuple(x.arg for x in new.args.args);assert oldnames==newnames
    # Independent binding from raw AST literal values; no source evaluation.
    call=ast.parse(argument_text,mode="eval").body
    assert type(call) is ast.Call and type(call.func) is ast.Name and call.func.id==name
    assert not call.args and len(call.keywords)==len(oldnames)
    expected={k.arg:ast.literal_eval(k.value) for k in call.keywords}
    assert set(expected)==set(oldnames)
    actual=ast.parse("x("+norm_input+")",mode="eval").body
    assert not actual.keywords and len(actual.args)==len(oldnames)
    for n, val in zip(oldnames,actual.args):assert strict_eq(expected[n],ast.literal_eval(val))
def outcome(code, inp, gold):
    t=time.process_time()
    admitted=admission(code)
    ok,v,steps,reason=interpret(code,inp) if admitted else (False,None,0,"static_rejection")
    answer_hash=None;correct=False
    if ok:
        try:
            val=repr(v)
            if not strict_eq(literal(val),v):
                ok=False;reason="output_not_lossless_literal"
        except LITERAL_ERRORS:
            ok=False;reason="output_not_lossless_literal"
        if ok:
            answer_hash=digest(val)
            try:correct=strict_eq(v,literal(gold))
            except LITERAL_ERRORS:correct=False
    return dict(admitted=admitted,emitted=ok,answer_sha256=answer_hash,correct=correct,steps=steps,reason=reason,cpu_s=time.process_time()-t)
def load(source):
    pin=json.loads(MAN.read_text());raw=(source/"test.parquet").read_bytes()
    ptr=(source/"lfs-pointer.txt").read_bytes()
    assert len(raw)==pin["bytes"] and digest(raw)==pin["parquet_sha256"]==pin["lfs_sha256"]
    assert digest(ptr)==pin["pointer_sha256"] and hashlib.sha1(f"blob {len(ptr)}\0".encode()+ptr).hexdigest()==pin["lfs_pointer_git_sha"]
    assert f"oid sha256:{pin['lfs_sha256']}" in ptr.decode()
    assert digest((ROOT/"tools/x359_bounded_python.py").read_bytes())==pin["interpreter_sha256"]
    data=pq.read_table(source/"test.parquet",columns=["question_id","id","function_name","code","input","output","contest_id"]).to_pylist()
    assert len(data)==len({x["id"] for x in data})==479
    assert len({x["question_id"] for x in data})==92 and len({x["contest_id"] for x in data})==45
    return data
def run(source,audit=False):
    start=time.process_time();data=load(source);load_cpu=time.process_time()-start
    rs=[]
    for x in data:
        code=x["code"];inp=x["input"];name=x["function_name"]
        # Normalize before reading the reference for scoring.
        t=time.process_time();nc,ni,why=normalize(code,inp,name);norm_cpu=time.process_time()-t
        if nc is not None: independent_binding(code,inp,name,nc,ni)
        gold=x["output"]
        rr=outcome(code,inp,gold)
        nr=outcome(nc,ni,gold) if nc is not None else dict(admitted=False,emitted=False,correct=False,answer_sha256=None,steps=0,cpu_s=0.,reason=why)
        rs.append(dict(id_sha256=digest(str(x["id"])),question_sha256=digest(str(x["question_id"])),
                       contest_sha256=digest(str(x["contest_id"])),code_sha256=digest(code),input_sha256=digest(inp),
                       reference_sha256=digest(gold),adapter=why,normalized_code_sha256=digest(nc) if nc is not None else None,
                       normalized_input_sha256=digest(ni) if ni is not None else None,adapter_cpu_s=norm_cpu,raw=rr,normalized=nr))
    groups={}
    for name in ["raw","normalized"]:
        def summary(rows):
            n=len(rows);v=[r[name] for r in rows];em=sum(y["emitted"] for y in v);cor=sum(y["correct"] for y in v)
            return dict(n=n,admitted=sum(y["admitted"] for y in v),emitted=em,correct=cor,wrong=em-cor,
                        agreement=cor/em if em else None,coverage=em/n,cpu_s=math.fsum(y["cpu_s"] for y in v),
                        steps=sum(y["steps"] for y in v),reasons=dict(collections.Counter(y["reason"] for y in v)))
        z=summary(rs);qs=collections.defaultdict(list);cs=collections.defaultdict(list)
        for r in rs:qs[r["question_sha256"]].append(r);cs[r["contest_sha256"]].append(r)
        z["question_groups"]={k:summary(v) for k,v in qs.items()}
        z["contest_groups"]={k:summary(v) for k,v in cs.items()}
        z["question_macro_coverage"]=math.fsum(x["coverage"] for x in z["question_groups"].values())/len(qs)
        z["question_macro_correct"]=math.fsum(x["correct"]/x["n"] for x in z["question_groups"].values())/len(qs)
        z["question_all_correct"]=sum(x["correct"]==x["n"] for x in z["question_groups"].values())
        z["question_partial"]=sum(0<x["emitted"]<x["n"] for x in z["question_groups"].values())
        z["contest_macro_correct"]=math.fsum(x["correct"]/x["n"] for x in z["contest_groups"].values())/len(cs)
        groups[name]=z
    n=groups["normalized"]
    report=dict(groups=groups,adapter_reasons=dict(collections.Counter(x["adapter"] for x in rs)),
                binding_checks=sum(x["adapter"]=="adapted" for x in rs),adapter_cpu_s=math.fsum(x["adapter_cpu_s"] for x in rs),
                load_cpu_s=load_cpu,total_cpu_s=time.process_time()-start,
                gates=dict(coverage=n["emitted"]>=72,agreement=n["agreement"] is not None and n["agreement"]>=.99,
                           vs_raw=n["correct"]>=groups["raw"]["correct"],representation=True))
    return rs,report
def strip_timing(obj):
    if isinstance(obj,dict):return {k:strip_timing(v) for k,v in obj.items() if not k.endswith("cpu_s")}
    if isinstance(obj,list):return [strip_timing(x) for x in obj]
    return obj
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true")
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    rows,report=run(a.source,a.audit)
    if a.audit:
        assert strip_timing(rows)==strip_timing(json.loads((a.output/"rows.json").read_text()))
        assert strip_timing(report)==strip_timing(json.loads((a.output/"report.json").read_text()))
        x={"rows":len(rows),"independent_bindings":report["binding_checks"],"source_replay":True}
        (a.output/"audit.json").write_text(serialize(x));print(json.dumps(x))
    else:
        (a.output/"rows.json").write_text(serialize(rows));(a.output/"report.json").write_text(serialize(report))
        print(json.dumps({k:v for k,v in report.items() if k!="groups"}))
if __name__=="__main__":main()
