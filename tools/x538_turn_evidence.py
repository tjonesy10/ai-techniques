"""Retrospective supporting-fact audit; never read numeric answer labels."""
import collections
import datetime
import hashlib
import json
import re
import sys
import time
import zipfile
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from runtime.persistent_worker import hash_of
from tools.x537_source_binding_audit import (
    PIN, TEXT_NUM, decimal_surface, independent_cells, operands, prose_index, table_values,
)


def parents(row):
    gold = row["annotation"].get("gold_ind")
    if not isinstance(gold, dict):
        return None
    valid = set()
    for key in gold:
        m = re.fullmatch(r"(text|table)_(0|[1-9][0-9]*)", key)
        if not m:
            return None
        region, index = m.groups()
        i = int(index)
        if region == "table":
            if i >= len(row["table"]):
                return None
            valid.add(("table", i))
        elif i < len(row["pre_text"]):
            valid.add(("pre_text", i))
        elif i < len(row["pre_text"]) + len(row["post_text"]):
            valid.add(("post_text", i-len(row["pre_text"])))
        else:
            return None
    return valid


def all_candidates(row):
    idx = collections.defaultdict(set)
    for (i,j), value in table_values(row):
        idx[value].add(("table",i,j,0))
    for value, addresses in prose_index(row).items():
        idx[value].update(addresses)
    return idx


def direct(row, support):
    idx = collections.defaultdict(set)
    for f,i in support:
        if f == "table":
            if i == 0:
                continue
            for j, raw in enumerate(row[f][i][1:], 1):
                v = decimal_surface(raw)
                if v is not None:
                    idx[v].add((f,i,j,0))
        else:
            for match in TEXT_NUM.finditer(row[f][i]):
                if len(match.group()) <= 24:
                    v = decimal_surface(match.group())
                    if v is not None:
                        idx[v].add((f,i,match.start(),match.end()))
    return idx


def source_digest(row):
    return hash_of([row[f] for f in ("table","pre_text","post_text")])


def size_cat(xs):
    return "zero" if not xs else "one" if len(xs)==1 else "multiple"


def run(turns, reverse=False):
    clock = time.perf_counter()
    c = collections.Counter()
    traces = []
    for i,row in (reversed(list(enumerate(turns))) if reverse else enumerate(turns)):
        c["turns"] += 1
        support = parents(row)
        if support is None:
            c["invalid_support"] += 1
            continue
        args = operands(row["annotation"]["cur_program"])
        if args is None:
            c["unsupported_program"] += 1
            continue
        full = all_candidates(row)
        independent = direct(row,support)
        singleton = True
        for arg,token in (reversed(list(enumerate(args))) if reverse else enumerate(args)):
            value = Fraction(token)
            before = full[value]
            after = {a for a in before if a[:2] in support}
            expected = independent[Decimal(token)]
            assert after == expected
            c["operands"] += 1
            c["full_"+size_cat(before)] += 1
            c["support_"+size_cat(after)] += 1
            c[size_cat(before)+"_to_"+size_cat(after)] += 1
            kinds = {a[0] == "table" for a in after}
            c["support_kind_"+("mixed" if len(kinds)==2 else "table" if kinds=={True} else "prose" if kinds else "none")] += 1
            singleton &= len(after)==1
            for f,j,k,l in after:
                raw = row[f][j][k] if f=="table" else row[f][j][k:l]
                assert decimal_surface(raw)==Decimal(token)
                c["exact_address_checks"] += 1
            if after:
                omit = after - {min(after)}
                assert omit != expected
                c["omission_reject"] += 1
                # Corrupt scalar while keeping the selected address set fixed.
                assert (value+1, after) != (Fraction(Decimal(token)), expected)
                c["value_reject"] += 1
            if before-after:
                bad = min(before-after)
                assert (after | {bad}) != expected
                c["outside_parent_reject"] += 1
            traces.append((i,arg,token,sorted(before),sorted(after)))
        if args and singleton:
            c["every_operand_unique"] += 1
        if args:
            c["turns_with_operands"] += 1
        else:
            c["no_numeric_operands"] += 1
    return dict(counts=dict(c),digest=hash_of(sorted(traces)),wall_s=time.perf_counter()-clock)


def main(source,dest):
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with open(source,"rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==PIN
    with zipfile.ZipFile(source) as z:
        dialogs=json.loads(z.read("data/dev.json"))
        turns=json.loads(z.read("data/dev_turn.json"))
    a=collections.Counter((source_digest(row),p) for row in dialogs for p in row["annotation"]["turn_program"])
    b=collections.Counter((source_digest(row),row["annotation"]["cur_program"]) for row in turns)
    f=run(turns);r=run(turns,True);c=f["counts"]
    gates=[len(turns)==1490,a==b,c["operands"]>0,
           c["exact_address_checks"]>0,
           min(c.get(k,0) for k in ("omission_reject","value_reject","outside_parent_reject"))>0,
           f["digest"]==r["digest"] and c==r["counts"] and max(f["wall_s"],r["wall_s"])<=120]
    result=dict(started_at=started,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                source_sha256=PIN,dialog_only=sum((a-b).values()),turn_only=sum((b-a).values()),
                forward=f,reverse=r,gates=gates)
    Path(dest).write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main(*sys.argv[1:])
