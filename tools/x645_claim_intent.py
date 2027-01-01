"""Controlled grammar source-universe replay, local only."""
import copy, hashlib, itertools, json, sys, time
from decimal import Decimal
from pathlib import Path
from tools import claim_expression as ce, research_query as rq

PIN = "e73dd7e19112b73b8978b65832821688ca028bd019855cc08694e137f21a60f3"
MODES = ("identical", "reorder", "unrelated", "ambiguous", "missing",
         "value_changed", "scope_changed", "operand_order", "operation")
ALLOWED = {"identical", "reorder", "unrelated"}
FAMILIES = ("dory1", "inkling3")
LABELS = ("current", "none", "refresh")

def resolve_again(original_text, original_claim, text, points):
    if not isinstance(text,str) or not isinstance(original_text,str) or not isinstance(original_claim,dict) or text != original_text:
        return False
    candidate = rq.query(text, points)
    return (candidate["status"] == "READY" and candidate["claim"] == original_claim
            and ce.compile_claim(original_claim, points)["status"] == "VALID")

def scenario(base, model, labels, mode):
    a,b=labels
    family=f"x372-{model}-forward-cpu"
    def question(x,y):
        return f'in family "{family}", report the signed cost delta: X372 / "{x}" minus X372 / "{y}"'
    original=question(a,b)
    a_id,b_id=(f"FP-X372-{model}-{label}" for label in labels)
    expected=Decimal(str(base[a_id]["cost_value"]))-Decimal(str(base[b_id]["cost_value"]))
    proposal=rq.query(original,base)
    assert proposal["status"]=="READY"
    claim=proposal["claim"]
    assert (claim["a"],claim["b"],claim["op"],claim["axis"])==(a_id,b_id,"delta","cost")
    assert claim["scope_digest"]==ce.digest(ce.scope(base[a_id]))
    assert abs(Decimal(str(claim["expected"]))-expected)<Decimal("0.000000001")
    changed=copy.deepcopy(base);text=original
    if mode=="reorder":
        changed=dict(reversed(list(changed.items())))
    elif mode in ("unrelated","ambiguous"):
        alias=copy.deepcopy(changed[a_id]);alias["id"]="FP-X645-added"
        if mode=="unrelated":alias["family"]="x645-other-family"
        changed[alias["id"]]=alias
    elif mode=="missing":del changed[a_id]
    elif mode=="value_changed":changed[a_id]["cost_value"]+=1
    elif mode=="scope_changed":changed[b_id]["boundary"]+=" changed"
    elif mode=="operand_order":text=question(b,a)
    elif mode=="operation":text=f'in family "{family}", report the percentage cost change of X372 / "{a}" relative to X372 / "{b}"'
    return original,claim,text,changed,mode in ALLOWED

def evaluate(source):
    rows=[];timing={k:0 for k in ("compiler","snapshot","reresolve")}
    base_digest=ce.digest(source)
    for model,labels,mode in itertools.product(FAMILIES,list(itertools.combinations(LABELS,2)),MODES):
        original,claim,text,points,expected=scenario(source,model,labels,mode)
        policies={
            "compiler":lambda: ce.compile_claim(claim,points)["status"]=="VALID",
            "snapshot":lambda: text==original and ce.digest(points)==base_digest and ce.compile_claim(claim,points)["status"]=="VALID",
            "reresolve":lambda: resolve_again(original,claim,text,points),
        }
        observed={}
        for name,policy in policies.items():
            started=time.process_time_ns();observed[name]=bool(policy());timing[name]+=time.process_time_ns()-started
        assert resolve_again(original,claim,text,dict(reversed(list(points.items()))))==observed["reresolve"]
        rows.append(dict(model=model,labels=labels,mode=mode,expected=expected,observed=observed))
    return rows,timing

def main():
    path=Path("data/frontier_points.jsonl")
    assert hashlib.sha256(path.read_bytes()).hexdigest()==PIN
    source=ce.load_points(path);assert len(source)==545
    all_timing=[];first=None
    for _ in range(5):
        tic=time.monotonic();rows,timing=evaluate(source)
        if first is None:first=rows
        else:assert rows==first
        all_timing.append(dict(cpu_ns=timing,wall_s=time.monotonic()-tic))
    metrics={p:dict(correct=sum(r["observed"][p]==r["expected"] for r in rows),
                    false_release=sum(r["observed"][p] and not r["expected"] for r in rows),
                    false_hold=sum(not r["observed"][p] and r["expected"] for r in rows))
             for p in rows[0]["observed"]}
    gates=[len(rows)==54,sum(r["expected"] for r in rows)==18,
           metrics["reresolve"]["correct"]==54,
           metrics["reresolve"]["false_release"]==0,
           metrics["reresolve"]["false_hold"]==0,
           all(not r["observed"]["reresolve"] for r in rows if r["mode"]=="ambiguous")]
    original,claim,text,points,_=scenario(source,"dory1",("current","none"),"identical")
    controls=[resolve_again(None,claim,None,points),resolve_again(original,None,text,points),resolve_again(original,{},text,points),resolve_again(original,claim,"",points)]
    assert controls==[False]*4
    print(json.dumps(dict(malformed_holds=len(controls),source_sha256=PIN,source_rows=len(source),rows=rows,metrics=metrics,gates=gates,timing=all_timing),sort_keys=True))
    if not all(gates):sys.exit(1)

if __name__=="__main__":main()
