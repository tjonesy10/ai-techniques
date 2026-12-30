"""Restricted typed MathQA DAG replay; no source prose is published."""
import hashlib
import json
import re
import resource
import sys
import time
import zipfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

from x508_preflight import PIN, inventory, template, sha

OPS = {"add", "subtract", "multiply", "divide", "power"}
COMMUTES = {"add", "multiply"}
CONSTANTS = {"const_" + str(x): x for x in [1, 2, 3, 4, 6, 10, 100, 1000, 60, 3600, 180]}
STEP = re.compile(r"([a-z_]+)\(\s*([^,()]+)\s*,\s*([^,()]+)\s*\)")
NUMBER = re.compile(r"\d+")
MAX_STEPS = 16

class Unsupported(ValueError):
    pass

def canonical(op, left, right):
    if op in COMMUTES and repr(left) > repr(right):
        left, right = right, left
    return (op, left, right)

def operation(op, a, b):
    if op == "add":
        v = a+b
    elif op == "subtract":
        v = a-b
    elif op == "multiply":
        v = a*b
    elif op == "divide":
        if not b:
            raise Unsupported("zero_divisor")
        v = a/b
    elif op == "power":
        if b.denominator != 1 or not 0 <= b <= 8 or abs(a) > 10**6:
            raise Unsupported("power_bound")
        v = a**int(b)
    else:
        raise Unsupported("operator")
    if v.numerator.bit_length() > 120 or v.denominator.bit_length() > 120:
        raise Unsupported("value_bound")
    return v

def linear(formula, numbers):
    text = formula.lower().strip().rstrip("|").strip()
    pieces = text.split("|")
    if not 1 <= len(pieces) <= MAX_STEPS:
        raise Unsupported("steps")
    trees, vals, refs, dep = [], [], [], []
    for i, p in enumerate(pieces):
        m = STEP.fullmatch(p.strip())
        if not m or m[1] not in OPS:
            raise Unsupported("linear_syntax_or_operator")
        op = m[1]
        def lookup(token):
            token = token.strip()
            if token in CONSTANTS:
                return ("const", CONSTANTS[token]), Fraction(CONSTANTS[token]), set(), set()
            if re.fullmatch(r"n\d+", token):
                j = int(token[1:])
                if j < len(numbers):
                    return ("lit", numbers[j]), Fraction(numbers[j]), {j}, set()
            if re.fullmatch(r"#\d+", token):
                j = int(token[1:])
                if j < i:
                    return trees[j], vals[j], refs[j], dep[j] | {j}
            raise Unsupported("linear_reference")
        a,b = lookup(m[2]), lookup(m[3])
        trees.append(canonical(op, a[0], b[0]))
        vals.append(operation(op, a[1], b[1]))
        refs.append(a[2] | b[2])
        dep.append(a[3] | b[3])
    if dep[-1] != set(range(len(pieces)-1)):
        raise Unsupported("dead_step")
    if not refs[-1]:
        raise Unsupported("no_input")
    return trees[-1], vals[-1], tuple(sorted(refs[-1])), len(pieces)

# Literal tree is a separately supplied annotation. It can disagree with the
# linear one; equality checks bound *values*, not same-valued mention identity.
def literal(formula):
    text = formula.lower().strip()
    tokens = re.findall(r"[a-z_][a-z_0-9]*|\d+|[(),]|\S", text)
    pos = 0
    def eat(expected):
        nonlocal pos
        if pos >= len(tokens) or tokens[pos] != expected:
            raise Unsupported("literal_syntax")
        pos += 1
    def node(depth=0):
        nonlocal pos
        if depth > MAX_STEPS or pos >= len(tokens):
            raise Unsupported("literal_depth")
        t = tokens[pos]; pos += 1
        if t in CONSTANTS:
            return ("const", CONSTANTS[t])
        if t.isdigit() and int(t) <= 999999:
            return ("lit", int(t))
        if t not in OPS:
            raise Unsupported("literal_operator_or_leaf")
        eat("("); a = node(depth+1); eat(","); b = node(depth+1); eat(")")
        return canonical(t, a, b)
    root = node()
    if pos != len(tokens):
        raise Unsupported("literal_trailing")
    return root

def selected_option(row):
    opts = row["options"]
    label = row["correct"].strip().lower()
    if label not in "abcde" or len(label) != 1:
        raise Unsupported("answer_label")
    if isinstance(opts, list):
        s = " , ".join(opts)
    elif isinstance(opts, str):
        s = opts
    else:
        raise Unsupported("options_type")
    matches = list(re.finditer(r"(?<!\w)([a-e])\s*\)", s.lower()))
    if [m[1] for m in matches] != list("abcde"):
        raise Unsupported("option_labels")
    i = ord(label)-ord("a")
    choice = s[matches[i].end():matches[i+1].start() if i<4 else len(s)].strip(" ,")
    # Only plain integers or decimals, optionally with one ordinary word unit.
    # No rounding, fractions, mixed units, ratios or guessing.
    m = re.fullmatch(r"(-?\s*\d+(?:\s*\.\s*\d+)?)\s*(?:[a-zA-Z]+)?", choice)
    if not m:
        raise Unsupported("option_surface")
    return Fraction(re.sub(r"\s+", "", m[1]))

def digest(x):
    return sha(json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False))

def cohort(path, split):
    raw = path.read_bytes()
    if sha(raw) != PIN:
        raise ValueError("archive digest")
    with zipfile.ZipFile(path) as z:
        prior = set()
        for name in ("train","dev","test"):
            data = json.loads(z.read(name+".json"))
            if name == split:
                seen = set()
                items = []
                for i, row in enumerate(data):
                    k = template(row["Problem"])
                    if inventory(row["Problem"]) is None or k in prior or k in seen:
                        continue
                    seen.add(k)
                    items.append((i, row, k))
                return items
            prior.update(template(r["Problem"]) for r in data)
    raise ValueError(split)

def evaluate(row):
    ns = list(map(int, NUMBER.findall(row["Problem"])))
    out = {"linear": None, "dual": None, "answer": None,
           "references": [], "steps": 0, "reason": ""}
    try:
        ans = selected_option(row)
        out["answer"] = str(ans)
    except Unsupported as ex:
        out["answer_reason"] = str(ex)
    try:
        tree, value, refs, size = linear(row["linear_formula"], ns)
        out.update(linear=str(value), references=list(refs), steps=size, tree_sha256=digest(tree))
    except Unsupported as ex:
        out["reason"] = str(ex)
        return out
    try:
        source = literal(row["annotated_formula"])
        if source != tree:
            raise Unsupported("literal_binding_disagrees")
        out["dual"] = str(value)
        out["reason"] = "dual_agrees"
    except Unsupported as ex:
        out["reason"] = str(ex)
    return out

def run(path, split):
    rows = cohort(path, split)
    start = time.process_time()
    receipts = []
    for i,row,k in rows:
        r=evaluate(row)
        r.update(row=i, template=k, question_sha256=sha(row["Problem"]),
                 revision=digest([row["Problem"],row["linear_formula"],row["annotated_formula"]]))
        receipts.append(r)
    metrics = {"n":len(rows), "reasons":dict(Counter(r["reason"] for r in receipts)),
               "linear_emitted":sum(r["linear"] is not None for r in receipts),
               "dual_emitted":sum(r["dual"] is not None for r in receipts),
               "linear_correct":sum(r["linear"] is not None and r["linear"]==r["answer"] for r in receipts),
               "dual_correct":sum(r["dual"] is not None and r["dual"]==r["answer"] for r in receipts),
               "linear_wrong_known":sum(r["linear"] is not None and r["answer"] is not None and r["linear"]!=r["answer"] for r in receipts),
               "dual_wrong_known":sum(r["dual"] is not None and r["answer"] is not None and r["dual"]!=r["answer"] for r in receipts),
               "linear_unscorable":sum(r["linear"] is not None and r["answer"] is None for r in receipts),
               "dual_unscorable":sum(r["dual"] is not None and r["answer"] is None for r in receipts),
               "dual_multistep":sum(r["dual"] is not None and r["steps"]>=2 for r in receipts),
               "cpu_seconds":time.process_time()-start,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    return metrics, receipts

if __name__ == "__main__":
    p,split,out=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])
    m,r=run(p,split)
    out.mkdir(parents=True,exist_ok=True)
    (out/"metrics.json").write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
    (out/"receipts.jsonl").write_text("".join(json.dumps(x,sort_keys=True)+"\n" for x in r))
    print(json.dumps(m,sort_keys=True))
