"""Bounded exact calculation contracts, independent of model proposals.

Units describe explicit cell surfaces, not inferred accounting dimensions.
An authorized contract must be supplied by an independent caller.
"""
from fractions import Fraction
from runtime.persistent_worker import hash_of, canon
import re

OPS = ("add", "subtract", "multiply", "divide")
CONSTANTS = frozenset((1, 2, 3, 4, 5, 6, 10, 12, 100, 1000, 1000000))
MAX_STEPS = 8
NUM = re.compile(r"-?\d+(?:\.\d{1,8})?")

class Hold(ValueError):
    pass

def surface(text):
    s = text.strip().replace(",", "").replace(" ", "")
    if s.startswith("(") and s.endswith(")"):
        s = "-" + s[1:-1]
    unit = "currency" if "$" in s else "untyped"
    if s.count("$") > 1:
        raise Hold("number")
    s = s.replace("$", "")
    if not NUM.fullmatch(s) or len(s) > 24:
        raise Hold("number")
    return Fraction(s), unit

def encode(v, unit):
    return [v.numerator, v.denominator, unit]

def decode(v):
    if (not isinstance(v, list) or len(v) != 3 or
        type(v[0]) is not int or type(v[1]) is not int or v[1] <= 0 or
        v[2] not in ("currency", "untyped", "scalar")):
        raise Hold("value_type")
    if max(abs(v[0]).bit_length(), v[1].bit_length()) > 120:
        raise Hold("value_bound")
    f = Fraction(v[0], v[1])
    if encode(f, v[2]) != v:
        raise Hold("noncanonical")
    return f, v[2]

def compute(op, a, b):
    x, ux = decode(a)
    y, uy = decode(b)
    if op in ("add", "subtract"):
        if ux != uy:
            raise Hold("unit")
        z, u = (x+y if op == "add" else x-y), ux
    elif op == "multiply":
        if ux == "currency" and uy == "currency":
            raise Hold("unit")
        z, u = x*y, ("currency" if "currency" in (ux,uy) else
                     "untyped" if "untyped" in (ux,uy) else "scalar")
    elif op == "divide":
        if y == 0:
            raise Hold("zero_divisor")
        if uy == "currency" and ux != "currency":
            raise Hold("unit")
        z, u = x/y, ("scalar" if ux == uy else ux)
    else:
        raise Hold("operator")
    out = encode(z,u)
    decode(out)
    return out

def run(program, cells):
    if not isinstance(program, list) or not 1 <= len(program) <= MAX_STEPS:
        raise Hold("steps")
    values, deps, used = [], [], []
    for i, step in enumerate(program):
        if not isinstance(step, list) or len(step) != 3 or step[0] not in OPS:
            raise Hold("operator")
        def arg(a):
            if not isinstance(a,list) or len(a)!=2:
                raise Hold("operand")
            tag,key=a
            if tag == "cell" and isinstance(key,str) and key in cells:
                decode(cells[key]); return cells[key],set(),{key}
            if tag == "const" and type(key) is int and key in CONSTANTS:
                return encode(Fraction(key),"scalar"),set(),set()
            if tag == "ref" and type(key) is int and 0 <= key < i:
                return values[key],deps[key]|{key},used[key]
            raise Hold("reference")
        a,b=arg(step[1]),arg(step[2])
        values.append(compute(step[0],a[0],b[0]))
        deps.append(a[1]|b[1]);used.append(a[2]|b[2])
    if deps[-1] != set(range(len(program)-1)) or not used[-1]:
        raise Hold("dead_or_unbound")
    return values

def receipt(program,cells,revision):
    body = dict(program=program, source=hash_of(cells), revision=revision,
                values=run(program,cells))
    return dict(body, digest=hash_of(body))

def accept(approved, cells, revision, candidate):
    """Exact comparison to independently authorized program and current snapshot.

    Not a signature, database transaction, semantic-intent or source-truth check.
    """
    try:
        return canon(candidate) == canon(receipt(approved,cells,revision))
    except (Hold, TypeError, ValueError, KeyError):
        return False
