"""Retrospective X372 admission: bind checked claims to pinned raw forward receipts."""
from __future__ import annotations
import copy
import hashlib
import json
import math
import statistics
import time
from decimal import Decimal
from pathlib import Path
from tools import claim_expression as ce

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "runs/X372-heldout-001"
PINS = ROOT / "docs/claim-inference-receipts-pins.json"
MODELS = ("dory1", "inkling3")
MODES = ("current", "none", "refresh")
PRECISION = Decimal("0.000001")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def finite(v):
    return type(v) in (int, float) and math.isfinite(v)


def decimal_time(v):
    require(finite(v) and v >= 0, "invalid timing")
    return Decimal(str(v))


def rounded(v):
    return v.quantize(PRECISION)


def sigmoid(v):
    return 1 / (1 + math.exp(-v)) if v >= 0 else math.exp(v) / (1 + math.exp(v))


def close(a, b):
    return finite(a) and abs(a - b) < 1e-12


def derive(manifest, result, checksum, report, backend):
    """Validate sanitized original receipt structure, then independently compute metrics."""
    require(result["backend"] == backend, "backend mismatch")
    pin = checksum[backend]["pin"]
    model = manifest["model_pins"][backend]
    require([pin["runtime"], pin["weights"], pin["loops"]] == model[2:], "model pin mismatch")
    proc = result["model_process"]
    chosen = {c["case"]: c for c in manifest["chosen"]}
    pairs = manifest["pairs"]
    ids = {p["id_sha256"] for p in pairs}
    require(len(chosen) == 6 and len(pairs) == len(ids) == 18, "manifest cardinality")
    require({(p["case"], p["mode"]) for p in pairs} == {(c,m) for c in chosen for m in MODES}, "pair coverage")
    require(proc["requested"] == 36 and proc["exit"] == 0 and len(result["rows"]) == 36, "incomplete forwards")
    require(set(result["results"]) == ids, "result IDs")
    expected_keys = {sha(f'{p["id_sha256"]}:{i}'.encode()) for p in pairs for i in (0,1)}
    require(set(proc["preflight"]) == expected_keys and len(expected_keys) == 36, "preflight coverage")
    stats = {mode: {"quality": 0, "cost": Decimal(0), "forwards": []} for mode in MODES}
    for n,pair in enumerate(pairs):
        pid, case, mode = pair["id_sha256"], pair["case"], pair["mode"]
        gold = chosen[case]["answer_digest"]
        options = pair["option_digests"]
        require(options[0] == options[1][::-1] and len(set(options[0])) == 2 and set(options[0]) == {gold, chosen[case]["distractor_digest"]}, "candidate identities")
        first, second = sorted(options[0])
        probabilities = []
        for i,row in enumerate(result["rows"][2*n:2*n+2]):
            key = sha(f"{pid}:{i}".encode())
            require((row["id"],row["key"],row["order"],row["options"]) == (pid,key,i,options[i]), "forward identity/order")
            require(type(row["tokens"]) is int and 0 < row["tokens"] <= 1024 and proc["preflight"][key] == row["tokens"], "token preflight")
            logits = row["logits"]
            require(len(logits) == 2 and all(finite(v) for v in logits + [row["normalizer"]]), "invalid logits")
            require(row["chosen"] in options[i] and logits[options[i].index(row["chosen"])] == max(logits), "raw choice mismatch")
            require(isinstance(row["native_sha256"], str) and len(row["native_sha256"]) == 64 and all(c in "0123456789abcdef" for c in row["native_sha256"]), "native digest format")
            idx = options[i].index(first)
            probabilities.append(sigmoid(logits[idx]-logits[1-idx]))
            stats[mode]["cost"] += decimal_time(row["cpu_s"])
            stats[mode]["forwards"].append({"key":key,"row_sha256":ce.digest(row)})
        q = sum(probabilities)/2
        guess = first if q >= 0.5 else second
        z = result["results"][pid]
        require((z["case"], z["mode"], z["gold"]) == (case,mode,gold), "pair annotation identity")
        require(type(z["correct"]) is bool and z["correct"] == (guess == gold), "pair correctness mismatch")
        require(z["pair"]["candidate"] == first and z["pair"]["choice"] == guess and close(z["pair"]["q"],q) and close(z["pair"]["gap"],abs(probabilities[0]-probabilities[1])) and close(z["gold_prob"],q if gold == first else 1-q), "pair probability mismatch")
        stats[mode]["quality"] += int(guess == gold)
    for m,s in stats.items():
        r = report["models"][backend]["modes"][m]
        require(len(s["forwards"]) == r["forwards"] == 12 and r["complete"] == 6 and s["quality"] == r["correct"], "report quality mismatch")
        require(rounded(s["cost"]) == rounded(decimal_time(r["forward_cpu_s"])), "report CPU mismatch")
    return stats


def admit(files, points, pins):
    """Validate immutable artifact identity plus semantic and point contracts."""
    require(set(files) == set(pins["files"]), "missing/extra artifact")
    for name, expected in pins["files"].items():
        require(sha(files[name]) == expected, f"artifact digest mismatch: {name}")
    parsed = {name: json.loads(blob) for name,blob in files.items()}
    out = {}
    meta = {p["id"]:p for p in pins["metadata"]}
    for b in MODELS:
        filename = f"{b}-result.json"
        stats = derive(parsed["manifest.json"],parsed[filename],parsed["checksum.json"],parsed["report.json"],b)
        for m,s in stats.items():
            pid = f"FP-X372-{b}-{m}"
            p = points.get(pid)
            require(p is not None, "missing point")
            contract = {k:v for k,v in p.items() if k not in ("cost_value","quality_value")}
            require(contract == meta[pid], "point metadata mismatch")
            require(type(p["quality_value"]) is int and p["quality_value"] == s["quality"], "point quality mismatch")
            require(decimal_time(p["cost_value"]) == rounded(s["cost"]), "point CPU mismatch")
            out[pid] = {"point_digest":ce.digest(p),"source_revision":pins["revision"],
                        "artifact":filename,"artifact_sha256":pins["files"][filename],
                        "manifest_sha256":pins["files"]["manifest.json"],
                        "forwards":s["forwards"],"quality":s["quality"],"cpu_s":str(rounded(s["cost"]))}
    return out


def claim(a, axis, b=None):
    op = "value" if b is None else "dominates"
    v, unit = ce.calculate(op,axis,a,b)
    return dict(op=op,axis=axis,a=a["id"],b=None if b is None else b["id"],
                a_digest=ce.digest(a),b_digest=None if b is None else ce.digest(b),
                scope_digest=ce.digest(ce.scope(a)),unit=unit,expected=v)


def bound_compile(c, points, admission):
    checked = ce.compile_claim(c,points)
    if checked["status"] != "VALID":
        return checked
    evidence = []
    for ref in checked["source_refs"]:
        receipt = admission.get(ref["id"])
        if receipt is None or ref["digest"] != receipt["point_digest"]:
            return {"status":"EVIDENCE_HOLD"}
        evidence.append(receipt)
    return {**checked,"inference_receipts":evidence}


def hold(fn):
    try:
        fn()
    except (ValueError,KeyError,TypeError,IndexError,ArithmeticError) as err:
        return str(err)
    return None


def mutate_result(rows, kind):
    if kind == "duplicate": rows["rows"][1] = copy.deepcopy(rows["rows"][0])
    elif kind == "omitted": rows["rows"].pop()
    elif kind == "order": rows["rows"][0],rows["rows"][1] = rows["rows"][1],rows["rows"][0]
    elif kind == "options": rows["rows"][0]["options"].reverse()
    elif kind == "compensation":
        rows["rows"][0]["cpu_s"] += 1
        rows["rows"][1]["cpu_s"] -= 1
    elif kind == "logits": rows["rows"][0]["logits"].reverse()
    elif kind == "native_hash": rows["rows"][0]["native_sha256"] = "0"*64
    elif kind == "gold": next(iter(rows["results"].values()))["gold"] = "0"*64
    elif kind == "backend": rows["backend"] = "other"
    else: raise ValueError(kind)


def run():
    pins=json.loads(PINS.read_text())
    points=ce.load_points(ROOT/"data/frontier_points.jsonl")
    points={p["id"]:points[p["id"]] for p in pins["metadata"]}
    files={name:(SOURCE/name).read_bytes() for name in pins["files"]}
    admitted=admit(files,points,pins)
    claims=[claim(p,axis) for p in points.values() for axis in ("quality","cost")]
    for b in MODELS:
        ps=[points[f"FP-X372-{b}-{m}"] for m in MODES]
        claims.extend(claim(ps[i],"both",ps[(i+1)%3]) for i in range(3))
    originals=[]
    for c in claims:
        base=ce.compile_claim(c,points); bound=bound_compile(c,points,admitted)
        require(base["status"] == bound["status"] == "VALID" and base["computed"] == bound["computed"],"valid claim failure")
        originals.append({"claim":c,"computed":base["computed"],"receipt_ids":[r["id"] for r in base["source_refs"]]})
    controls=[]
    for pid,p in points.items():
        for k in ("cost_value","quality_value","run_id","boundary"):
            changed=copy.deepcopy(points); q=changed[pid]
            q[k] = q[k]+1 if k in ("cost_value","quality_value") else q[k]+" altered"
            c=claim(q,"quality" if k=="quality_value" else "cost")
            base=ce.compile_claim(c,changed)["status"]
            reason=hold(lambda:admit(files,changed,pins))
            cached=bound_compile(c,changed,admitted)["status"]
            controls.append({"case":pid,"mutation":k,"aggregate":base,"bound":reason,"cached":cached})
    for b in MODELS:
        name=f"{b}-result.json"
        for k in ("absent","duplicate","omitted","order","options","compensation","logits","native_hash","gold","backend"):
            changed=dict(files); semantic=None
            if k=="absent": del changed[name]
            else:
                z=json.loads(files[name]);mutate_result(z,k)
                # Preserve original byte serialization convention as much as possible.
                changed[name]=(json.dumps(z,sort_keys=True,indent=2)+"\n").encode()
                semantic=hold(lambda:derive(json.loads(files["manifest.json"]),z,json.loads(files["checksum.json"]),json.loads(files["report.json"]),b))
            c=claim(points[f"FP-X372-{b}-current"],"cost")
            controls.append({"case":b,"mutation":k,"aggregate":ce.compile_claim(c,points)["status"],
                             "bound":hold(lambda:admit(changed,points,pins)),"semantic_only":semantic})
    times=[]
    for rep in range(5):
        for arm in (("aggregate","bound","amortized") if rep%2==0 else ("amortized","bound","aggregate")):
            t=time.process_time()
            # Include ledger parsing and source reads in non-amortized arms.
            if arm=="amortized":
                outputs=[bound_compile(c,points,admitted) for c in claims]
            else:
                ps=ce.load_points(ROOT/"data/frontier_points.jsonl")
                if arm=="bound":
                    a=admit({name:(SOURCE/name).read_bytes() for name in pins["files"]},ps,pins)
                    outputs=[bound_compile(c,ps,a) for c in claims]
                else: outputs=[ce.compile_claim(c,ps) for c in claims]
            elapsed=time.process_time()-t
            require(all(o["status"]=="VALID" for o in outputs),"timing replay mismatch")
            times.append({"repeat":rep,"arm":arm,"cpu_s":elapsed})
    gates=[len(admitted)==6,sum(len(x["forwards"]) for x in admitted.values())==72,len(originals)==18,
           len(controls)==44,all(c["aggregate"]=="VALID" and c["bound"] is not None for c in controls),
           all(c.get("cached","EVIDENCE_HOLD")=="EVIDENCE_HOLD" for c in controls)]
    return {"gates":gates,"points":admitted,"claims":originals,"controls":controls,"timing":times,
            "median_cpu_s":{a:statistics.median(t["cpu_s"] for t in times if t["arm"]==a) for a in ("aggregate","bound","amortized")}}


if __name__=="__main__":
    import sys
    result=run()
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({"gates":result["gates"],"median_cpu_s":result["median_cpu_s"],"control_count":len(result["controls"])}))
    if not all(result["gates"]): raise SystemExit(1)
