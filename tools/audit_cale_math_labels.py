"""Static review of pinned Cale math fixtures; never import or run upstream code.

Usage: python tools/audit_cale_math_labels.py /path/to/eval_suites.py
"""
import ast
import hashlib
import itertools
import json
import math
import pathlib
import sys
from fractions import Fraction as F


def independently_derived():
    # Derived from the question parameters, not the upstream answer fields.
    return [
        sum(i for i in range(1, 361) if 360 % i == 0),
        F(9 * 40, math.isqrt(9**2 + 40**2)),
        sum((i % 3 == 0) != (i % 5 == 0) for i in range(1, 501)),
        next(x for x in range(7, 17) if x * (x - 6) == 16),
        sum(F(1, k * (k + 1)) for k in range(1, 100)),
        len(set(itertools.permutations("BANANA"))),
        F(5) / (1 - F(1, 3)),
        (pow(3, 2027, 10) + pow(7, 2027, 10)) % 10,
        math.factorial(7 - 1),
        3 - 9 + 4,  # positive critical point x=1; second derivative positive
        sum(x for x in range(-8, 9) if 4**F(x) - 5 * 2**F(x) + 4 == 0),
        math.comb(5, 3) * 2**3,
        next(n for n in range(1, 30) if math.factorial(n) % 2**10 == 0),
        math.isqrt(5**2 + 3**2 - 9),
        sum(range(1, 50, 2)),
        11**3 - 3 * 28 * 11,
        F(1, sum(any(t) for t in itertools.product((0, 1), repeat=3))),
        sum(x for x in range(-20, 21) if abs(2*x - 5) <= 7),
        sum(x*x for x in (4, 3, 3, -4)),  # trace(A^2) for symmetric A
        sum(math.gcd(x, 60) == 1 for x in range(1, 61)),
        4 + F(10-4, 3-1) * (5-1),
        4 + 2,  # endpoint antiderivative evaluation
        math.comb(9, 4),  # leading zero disallowed in increasing digits
        math.isqrt(2026),
    ]


def audit(path):
    raw = pathlib.Path(path).read_bytes()
    tree = ast.parse(raw)
    nodes = [node for node in tree.body if isinstance(node, ast.AnnAssign)
             and isinstance(node.target, ast.Name) and node.target.id == "MATH_24"]
    assert len(nodes) == 1
    items = ast.literal_eval(nodes[0].value)
    expect = independently_derived()
    assert len(items) == len(expect) == 24
    rows = []
    for i, (item, value) in enumerate(zip(items, expect)):
        assert item["id"] == f"math-{i:02d}"
        rows.append({"id": item["id"], "source": item["answer"],
                     "independent": str(value), "matches": F(item["answer"]) == F(value)})
    return {"sha256": hashlib.sha256(raw).hexdigest(), "rows": rows,
            "matched": sum(row["matches"] for row in rows)}


if __name__ == "__main__":
    result = audit(sys.argv[1])
    print(json.dumps(result, indent=2))
    sys.exit(result["matched"] != 24)
