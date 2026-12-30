"""MathQA source-only eligibility and development annotation audit.

No test rationale, formula, option, category or answer is accessed.
The source archive is read as data only; never execute its dataset helper.
"""
import hashlib
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

PIN = "7344f30456a7aef3176d4866cc953b35b41bec44eda6b00cdbcfde2876b2f07a"
MEMBERS = {"train.json": 23388469, "dev.json": 3505596, "test.json": 2346754}
BINARY = re.compile(r"(add|subtract|multiply|divide)\(\s*(\d+)\s*,\s*(\d+)\s*\)")
EXPR = re.compile(r"(?<![\d.])([0-9]+)\s*([+*/-])\s*([0-9]+)\s*=\s*([0-9]+)(?![\d.])")
NUM = re.compile(r"\d+")
OP = {"+": "add", "-": "subtract", "*": "multiply", "/": "divide"}


def sha(s):
    return hashlib.sha256(s.encode() if isinstance(s, str) else s).hexdigest()


def template(problem):
    return sha(" ".join(re.findall(r"[a-z]+|#", re.sub(r"\d+", "#", problem.lower()))))


def inventory(problem):
    # Narrow, positive integer surface contract. Do not reinterpret fractions,
    # decimal punctuation or comma-grouped integers as separate operands.
    if re.search(r"\d\s*[.,/]\s*\d|(?<!\w)-\s*\d|\d\s*[eE][+-]?\d", problem):
        return None
    values = list(dict.fromkeys(map(int, NUM.findall(problem))))
    return values if 3 <= len(values) <= 6 and max(values) <= 999999 else None


def canon(op, a, b):
    if op in ("add", "multiply"):
        a, b = sorted((a, b))
    return op, a, b


def development(row, values):
    match = BINARY.fullmatch(row["annotated_formula"].strip())
    if not match:
        return "not_binary_literal"
    op, a, b = match.groups()
    a, b = int(a), int(b)
    if a == b or a not in values or b not in values:
        return "not_distinct_source_values"
    # Only publisher rationale evidence, never a claim of reasoning from question.
    choices = {canon(OP[s], int(x), int(y)) for x, s, y, _ in EXPR.findall(row["Rationale"])
               if int(x) in values and int(y) in values and x != y}
    if not choices:
        return "no_explicit_source_equation"
    if len(choices) != 1:
        return "multiple_explicit_equations"
    return "unique_agrees" if choices == {canon(op, a, b)} else "unique_disagrees"


def audit(path):
    raw = path.read_bytes()
    if sha(raw) != PIN:
        raise ValueError("archive digest")
    manifest = []
    stats = {}
    prior = set()
    with zipfile.ZipFile(path) as z:
        for member, size in MEMBERS.items():
            entries = [i for i in z.infolist() if i.filename == member]
            if len(entries) != 1 or entries[0].file_size != size:
                raise ValueError("archive member")
            data = z.read(member)
            rows = json.loads(data)
            groups = {}
            for i, row in enumerate(rows):
                question = row["Problem"]
                key = template(question)
                n = inventory(question)
                if n is not None and key not in prior:
                    groups.setdefault(key, (i, sha(question), n))
            counts = Counter()
            if member == "dev.json":
                for i, _, values in groups.values():
                    counts[development(rows[i], values)] += 1
            stats[member] = dict(rows=len(rows), sha256=sha(data),
                                 disjoint_groups=len(groups),
                                 inventory_counts=dict(Counter(len(n) for _, _, n in groups.values())),
                                 development_formula_and_rationale=dict(counts))
            if member == "test.json":
                manifest = [{"row": i, "question_sha256": q, "masked_template_sha256": k, "inventory_size": len(n)}
                            for k, (i, q, n) in sorted(groups.items())]
            prior.update(template(row["Problem"]) for row in rows)
    return {"archive_sha256": PIN, "splits": stats, "test_manifest": manifest,
            "test_accessed_fields": ["Problem"], "heldout_labels_scored": 0}


if __name__ == "__main__":
    result = audit(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
